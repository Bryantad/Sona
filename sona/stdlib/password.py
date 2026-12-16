"""
password - Password hashing and validation for Sona stdlib

Provides secure password operations:
- hash: Hash password securely
- verify: Verify password against hash
- Uses PBKDF2 with SHA256
"""

import base64
import hashlib
import hmac
import os


_MAX_PBKDF2_ITERATIONS = 2_000_000
_DEFAULT_PBKDF2_ITERATIONS = 600_000


def hash(password, iterations=_DEFAULT_PBKDF2_ITERATIONS):
    """
    Hash password securely using PBKDF2.
    
    Args:
        password: Plain text password
        iterations: PBKDF2 work factor (default 600000; accepted range 1..2000000)
    
    Returns:
        Hashed password string (includes salt)
    
    Example:
        hashed = password.hash("mypassword123")
        # Store hashed in database
    """
    if isinstance(iterations, bool) or not isinstance(iterations, int):
        raise ValueError("iterations must be an integer")
    if not 1 <= iterations <= _MAX_PBKDF2_ITERATIONS:
        raise ValueError(
            f"iterations must be between 1 and {_MAX_PBKDF2_ITERATIONS}"
        )

    if isinstance(password, str):
        password = password.encode('utf-8')
    
    # Generate random salt
    salt = os.urandom(32)
    
    # Hash password
    key = hashlib.pbkdf2_hmac(
        'sha256',
        password,
        salt,
        iterations
    )
    
    # Encode as base64 for storage
    salt_b64 = base64.b64encode(salt).decode('utf-8')
    key_b64 = base64.b64encode(key).decode('utf-8')
    
    return f"pbkdf2:sha256:{iterations}${salt_b64}${key_b64}"


def verify(password, hashed):
    """
    Verify password against hash.
    
    Args:
        password: Plain text password
        hashed: Hashed password from hash()
    
    Returns:
        True if password matches, False otherwise
    
    Example:
        is_valid = password.verify("mypassword123", stored_hash)
    """
    try:
        # Verify hashes emitted by the previous Sona-authored implementation.
        legacy_parts = hashed.split(':')
        if (
            len(legacy_parts) == 5
            and legacy_parts[0] == 'sona'
            and legacy_parts[1] == 'sha256'
            and legacy_parts[2] == '1'
        ):
            if isinstance(password, str):
                password = password.encode('utf-8')
            legacy_message = password + b':' + legacy_parts[3].encode('ascii')
            actual_digest = hashlib.sha256(legacy_message).hexdigest()
            return hmac.compare_digest(actual_digest, legacy_parts[4])

        # Parse hash components
        parts = hashed.split('$')
        if len(parts) != 3:
            return False
        
        algorithm_info, salt_b64, key_b64 = parts
        
        # Extract algorithm and iterations
        alg_parts = algorithm_info.split(':')
        if len(alg_parts) != 3 or alg_parts[0] != 'pbkdf2':
            return False
        
        iterations = int(alg_parts[2])
        if not 1 <= iterations <= _MAX_PBKDF2_ITERATIONS:
            return False
        
        # Decode salt and key
        salt = base64.b64decode(salt_b64, validate=True)
        expected_key = base64.b64decode(key_b64, validate=True)
        if len(salt) < 16 or not 1 <= len(expected_key) <= 64:
            return False
        
        # Hash provided password
        if isinstance(password, str):
            password = password.encode('utf-8')
        
        key = hashlib.pbkdf2_hmac(
            'sha256',
            password,
            salt,
            iterations
        )
        
        # Compare keys securely
        return hmac.compare_digest(key, expected_key)
    
    except Exception:
        return False


def generate(length=16, include_special=True):
    """
    Generate random password.
    
    Args:
        length: Password length (default 16)
        include_special: Include special characters
    
    Returns:
        Random password string
    
    Example:
        pwd = password.generate(20)
    """
    import string
    import secrets
    
    chars = string.ascii_letters + string.digits
    if include_special:
        chars += '!@#$%^&*()_+-=[]{}|'
    
    return ''.join(secrets.choice(chars) for _ in range(length))


def strength(password):
    """
    Check password strength.
    
    Args:
        password: Password to check
    
    Returns:
        Dictionary with strength info
    
    Example:
        info = password.strength("mypassword123")
        # {
        #   "score": 3,  # 1-5
        #   "length": 13,
        #   "has_upper": True,
        #   "has_lower": True,
        #   "has_digit": True,
        #   "has_special": False
        # }
    """
    import string
    
    length = len(password)
    has_upper = any(c in string.ascii_uppercase for c in password)
    has_lower = any(c in string.ascii_lowercase for c in password)
    has_digit = any(c in string.digits for c in password)
    has_special = any(c in '!@#$%^&*()_+-=[]{}|' for c in password)
    
    # Calculate score
    score = 0
    if length >= 8:
        score += 1
    if length >= 12:
        score += 1
    if has_upper and has_lower:
        score += 1
    if has_digit:
        score += 1
    if has_special:
        score += 1
    
    return {
        'score': min(score, 5),
        'length': length,
        'has_upper': has_upper,
        'has_lower': has_lower,
        'has_digit': has_digit,
        'has_special': has_special
    }


def validate_policy(password, min_length=8, require_upper=True, 
                   require_lower=True, require_digit=True, require_special=False):
    """Validate password against policy."""
    import string
    
    if len(password) < min_length:
        return False
    
    if require_upper and not any(c in string.ascii_uppercase for c in password):
        return False
    
    if require_lower and not any(c in string.ascii_lowercase for c in password):
        return False
    
    if require_digit and not any(c in string.digits for c in password):
        return False
    
    if require_special and not any(c in '!@#$%^&*()_+-=[]{}|' for c in password):
        return False
    
    return True


def generate_memorable(num_words=4, separator='-'):
    """Generate memorable password from random words."""
    import secrets
    
    # Simple word list
    words = [
        'alpha', 'bravo', 'charlie', 'delta', 'echo', 'foxtrot',
        'golf', 'hotel', 'india', 'juliet', 'kilo', 'lima',
        'mike', 'november', 'oscar', 'papa', 'quebec', 'romeo',
        'sierra', 'tango', 'uniform', 'victor', 'whiskey', 'xray',
        'yankee', 'zulu'
    ]
    
    selected = [secrets.choice(words) for _ in range(num_words)]
    return separator.join(selected)


def is_weak(password):
    """Check if password is commonly weak."""
    weak_passwords = [
        'password', '123456', '12345678', 'qwerty', 'abc123',
        'monkey', 'letmein', 'trustno1', 'dragon', 'baseball',
        'iloveyou', 'master', 'sunshine', 'ashley', 'bailey'
    ]
    
    return password.lower() in weak_passwords


__all__ = [
    'hash',
    'verify',
    'generate',
    'strength',
    'validate_policy',
    'generate_memorable',
    'is_weak',
]
