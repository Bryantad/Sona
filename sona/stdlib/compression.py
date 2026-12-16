"""
compression - File compression utilities for Sona stdlib

Provides utilities for working with compressed files:
- zip: Create ZIP archive from directory
- unzip: Extract ZIP archive
- gzip: Compress file with gzip
- tar: Create TAR archive with optional compression
"""

import gzip as _gzip
import os
import shutil
import stat
import tarfile
import time
import zipfile


def _path_is_within(directory, path):
    """Return whether an absolute path is contained by an absolute directory."""
    try:
        common = os.path.commonpath((directory, path))
    except ValueError:
        return False
    return os.path.normcase(common) == os.path.normcase(directory)


def _validate_archive_member_path(dest_dir, member_name):
    member_path = os.path.abspath(os.path.join(dest_dir, member_name))
    if not _path_is_within(dest_dir, member_path):
        raise ValueError(f"Path traversal attempt detected: {member_name}")

    # An archive can otherwise follow a pre-existing symlink/junction inside
    # the destination and write outside the extraction root.
    resolved_root = os.path.realpath(dest_dir)
    resolved_member = os.path.realpath(member_path)
    if not _path_is_within(resolved_root, resolved_member):
        raise ValueError(f"Path traversal attempt detected: {member_name}")


def _is_symlink_or_junction(path):
    if os.path.islink(path):
        return True
    isjunction = getattr(os.path, 'isjunction', None)
    if callable(isjunction) and isjunction(path):
        return True
    if os.name == 'nt':
        attributes = os.lstat(path).st_file_attributes
        return bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return False


def _open_zip_source(path, source_root):
    """Open a regular in-tree ZIP input without following a raced link."""
    source_root = os.path.realpath(source_root)
    resolved_path = os.path.realpath(path)
    if not _path_is_within(source_root, resolved_path):
        raise ValueError(f"ZIP source resolves outside source directory: {path}")
    if _is_symlink_or_junction(path):
        raise ValueError(f"Symbolic links are not supported in ZIP sources: {path}")

    try:
        before = os.stat(path, follow_symlinks=False)
    except OSError as exc:
        raise ValueError(f"ZIP source changed during archive creation: {path}") from exc
    if not stat.S_ISREG(before.st_mode):
        raise ValueError(f"ZIP source is not a regular file: {path}")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ValueError(f"ZIP source changed during archive creation: {path}") from exc

    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
            raise ValueError(f"ZIP source changed during archive creation: {path}")
        source = os.fdopen(descriptor, "rb")
    except BaseException:
        os.close(descriptor)
        raise
    return source, opened


def zip(source_dir, output_file=None):
    """
    Create a ZIP archive from a directory that contains no symbolic links or
    Windows junctions. When the output is inside the source tree, it is not
    added to the archive being created. An output hard-linked to a distinct
    source file is rejected before that source can be truncated.

    Args:
        source_dir: Directory to compress
        output_file: Output ZIP file path (default: source_dir + '.zip')

    Returns:
        Path to created ZIP file

    Example:
        compression.zip("myproject", "myproject.zip")
        compression.zip("data")  # Creates data.zip
    """
    if output_file is None:
        output_file = source_dir.rstrip('/\\') + '.zip'

    source_root = os.path.abspath(source_dir)
    if not os.path.exists(source_root):
        raise FileNotFoundError(f"ZIP source directory does not exist: {source_dir}")
    if not os.path.isdir(source_root):
        raise NotADirectoryError(f"ZIP source is not a directory: {source_dir}")
    if _is_symlink_or_junction(source_root):
        raise ValueError(
            "Symbolic links are not supported in ZIP sources (including junctions)"
        )
    output_path = os.path.abspath(output_file)
    output_path_key = os.path.normcase(output_path)
    for root, dirs, files in os.walk(source_root, followlinks=False):
        for entry in dirs + files:
            path = os.path.join(root, entry)
            if _is_symlink_or_junction(path):
                relative = os.path.relpath(path, source_root)
                raise ValueError(
                    "Symbolic links are not supported in ZIP sources "
                    f"(including junctions): {relative}"
                )
        if os.path.exists(output_path):
            for file in files:
                source_path = os.path.abspath(os.path.join(root, file))
                if os.path.normcase(source_path) == output_path_key:
                    continue
                if os.path.samefile(output_path, source_path):
                    relative = os.path.relpath(source_path, source_root)
                    raise ValueError(
                        f"ZIP output aliases a source file: {relative}"
                    )

    with zipfile.ZipFile(output_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, _dirs, files in os.walk(source_root, followlinks=False):
            for file in files:
                file_path = os.path.join(root, file)
                if os.path.normcase(os.path.abspath(file_path)) == output_path_key:
                    continue
                arcname = os.path.relpath(file_path, source_root)
                source, opened = _open_zip_source(file_path, source_root)
                with source:
                    date_time = time.localtime(opened.st_mtime)[:6]
                    if date_time[0] < 1980:
                        date_time = (1980, 1, 1, 0, 0, 0)
                    elif date_time[0] > 2107:
                        date_time = (2107, 12, 31, 23, 59, 58)
                    info = zipfile.ZipInfo(
                        arcname,
                        date_time=date_time,
                    )
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.file_size = opened.st_size
                    info.external_attr = (
                        stat.S_IFREG | stat.S_IMODE(opened.st_mode)
                    ) << 16
                    with zf.open(info, "w") as destination:
                        shutil.copyfileobj(source, destination)

    return output_file


def unzip(zip_file, dest_dir=None):
    """
    Extract a ZIP archive.

    Args:
        zip_file: Path to ZIP file
        dest_dir: Destination directory (default: current directory)

    Returns:
        Path to extraction directory

    Example:
        compression.unzip("archive.zip", "extracted")
        compression.unzip("data.zip")  # Extracts to current directory
    """
    if dest_dir is None:
        dest_dir = os.getcwd()

    dest_dir = os.path.abspath(dest_dir)

    with zipfile.ZipFile(zip_file, 'r') as zf:
        # Security: Validate all paths to prevent path traversal
        for member in zf.namelist():
            _validate_archive_member_path(dest_dir, member)
        zf.extractall(dest_dir)

    return dest_dir


def gzip(input_file, output_file=None):
    """
    Compress a file with gzip.

    Args:
        input_file: File to compress
        output_file: Output file path (default: input_file + '.gz')

    Returns:
        Path to compressed file

    Example:
        compression.gzip("data.txt", "data.txt.gz")
        compression.gzip("log.txt")  # Creates log.txt.gz
    """
    if output_file is None:
        output_file = input_file + '.gz'

    with open(input_file, 'rb') as f_in:
        with _gzip.open(output_file, 'wb') as f_out:
            shutil.copyfileobj(f_in, f_out)

    return output_file


def gunzip(input_file, output_file=None):
    """
    Decompress a gzip file.

    Args:
        input_file: Gzipped file to decompress
        output_file: Output file path (default: removes .gz extension)

    Returns:
        Path to decompressed file

    Example:
        compression.gunzip("data.txt.gz", "data.txt")
        compression.gunzip("log.txt.gz")  # Creates log.txt
    """
    if output_file is None:
        if input_file.endswith('.gz'):
            output_file = input_file[:-3]
        else:
            output_file = input_file + '.decompressed'

    with _gzip.open(input_file, 'rb') as f_in:
        with open(output_file, 'wb') as f_out:
            shutil.copyfileobj(f_in, f_out)

    return output_file


def tar(source_dir, output_file=None, mode='gz'):
    """
    Create a TAR archive with optional compression.

    Args:
        source_dir: Directory to archive
        output_file: Output TAR file path (default: source_dir + extension)
        mode: Compression mode:
            - 'gz': gzip compression (default) → .tar.gz
            - 'bz2': bzip2 compression → .tar.bz2
            - 'xz': xz compression → .tar.xz
            - '': no compression → .tar

    Returns:
        Path to created TAR file

    Example:
        compression.tar("project", "project.tar.gz", mode="gz")
        compression.tar("data", mode="bz2")  # Creates data.tar.bz2
        compression.tar("logs", mode="")     # Creates logs.tar (no compression)
    """
    # Determine output file and tar mode
    if output_file is None:
        base = source_dir.rstrip('/\\')
        if mode == 'gz':
            output_file = base + '.tar.gz'
        elif mode == 'bz2':
            output_file = base + '.tar.bz2'
        elif mode == 'xz':
            output_file = base + '.tar.xz'
        else:
            output_file = base + '.tar'

    # Determine tar open mode
    if mode == 'gz':
        tar_mode = 'w:gz'
    elif mode == 'bz2':
        tar_mode = 'w:bz2'
    elif mode == 'xz':
        tar_mode = 'w:xz'
    else:
        tar_mode = 'w'

    with tarfile.open(output_file, tar_mode) as tf:
        tf.add(source_dir, arcname=os.path.basename(source_dir))

    return output_file


def untar(tar_file, dest_dir=None):
    """
    Extract a TAR archive (supports gz, bz2, xz compression).

    Args:
        tar_file: Path to TAR file
        dest_dir: Destination directory (default: current directory)

    Returns:
        Path to extraction directory

    Example:
        compression.untar("archive.tar.gz", "extracted")
        compression.untar("data.tar")  # Extracts to current directory
    """
    if dest_dir is None:
        dest_dir = os.getcwd()

    dest_dir = os.path.abspath(dest_dir)

    with tarfile.open(tar_file, 'r:*') as tf:
        members = tf.getmembers()
        for member in members:
            _validate_archive_member_path(dest_dir, member.name)

        data_filter = getattr(tarfile, 'data_filter', None)
        if callable(data_filter):
            # Preflight the full archive so a rejected link is found before any
            # member is written, then retain the filter during extraction.
            for member in members:
                try:
                    data_filter(member, dest_dir)
                except tarfile.FilterError as exc:
                    raise ValueError(
                        f"Unsafe archive member: {member.name}"
                    ) from exc
            tf.extractall(dest_dir, members=members, filter='data')
        else:
            # Older supported Python patch releases may lack extraction
            # filters. Regular files and directories need no link resolution.
            for member in members:
                if not member.isfile() and not member.isdir():
                    raise ValueError(f"Unsafe archive member: {member.name}")
            tf.extractall(dest_dir, members=members)

    return dest_dir


def compress_string(text, encoding='utf-8'):
    """
    Compress a string using gzip.

    Args:
        text: String to compress
        encoding: Text encoding

    Returns:
        Compressed bytes

    Example:
        compressed = compress_string("Hello World!")
    """
    return _gzip.compress(text.encode(encoding))


def decompress_string(data, encoding='utf-8'):
    """
    Decompress gzipped bytes to string.

    Args:
        data: Compressed bytes
        encoding: Text encoding

    Returns:
        Decompressed string

    Example:
        text = decompress_string(compressed_data)
    """
    return _gzip.decompress(data).decode(encoding)


def list_zip(zip_file):
    """
    List contents of ZIP archive.

    Args:
        zip_file: Path to ZIP file

    Returns:
        List of file names in archive

    Example:
        files = list_zip("archive.zip")
        for file in files:
            print(file)
    """
    with zipfile.ZipFile(zip_file, 'r') as zf:
        return zf.namelist()


def list_tar(tar_file):
    """
    List contents of TAR archive.

    Args:
        tar_file: Path to TAR file

    Returns:
        List of file names in archive

    Example:
        files = list_tar("archive.tar.gz")
        for file in files:
            print(file)
    """
    with tarfile.open(tar_file, 'r:*') as tf:
        return tf.getnames()


def is_compressed(file_path):
    """
    Check if file appears to be compressed.

    Args:
        file_path: Path to file

    Returns:
        True if file extension indicates compression

    Example:
        if is_compressed("data.gz"):
            print("File is compressed")
    """
    compressed_extensions = (
        '.gz', '.bz2', '.xz', '.zip', '.tar.gz',
        '.tar.bz2', '.tar.xz', '.tgz', '.tbz2'
    )
    return file_path.lower().endswith(compressed_extensions)


def get_compression_type(file_path):
    """
    Detect compression type from file extension.

    Args:
        file_path: Path to file

    Returns:
        Compression type string or None

    Example:
        comp_type = get_compression_type("data.tar.gz")
        print(comp_type)  # "tar.gz"
    """
    file_lower = file_path.lower()

    if file_lower.endswith('.tar.gz') or file_lower.endswith('.tgz'):
        return 'tar.gz'
    elif file_lower.endswith('.tar.bz2') or file_lower.endswith('.tbz2'):
        return 'tar.bz2'
    elif file_lower.endswith('.tar.xz'):
        return 'tar.xz'
    elif file_lower.endswith('.tar'):
        return 'tar'
    elif file_lower.endswith('.gz'):
        return 'gz'
    elif file_lower.endswith('.bz2'):
        return 'bz2'
    elif file_lower.endswith('.xz'):
        return 'xz'
    elif file_lower.endswith('.zip'):
        return 'zip'

    return None


__all__ = [
    'zip',
    'unzip',
    'gzip',
    'gunzip',
    'tar',
    'untar',
    'compress_string',
    'decompress_string',
    'list_zip',
    'list_tar',
    'is_compressed',
    'get_compression_type',
]
