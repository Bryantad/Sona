# ruff: noqa: RUF001

"""Locale selection for human-facing Sona messages.

Machine-readable identifiers and payloads must never pass through this module.
"""

# CJK/full-width punctuation is intentional in translated human-facing strings.

from __future__ import annotations

import json
import locale as system_locale
import os
import unicodedata
from contextvars import ContextVar
from pathlib import Path
from string import Formatter
from typing import Any

SUPPORTED_LOCALES = frozenset({"en", "es", "ja", "zh-CN"})
_active_locale: ContextVar[str] = ContextVar("sona_active_locale", default="en")

_MESSAGES = {
    "es": {
        "cli.help.description": (
            "Sona v{version}: programas sencillos con evidencia de ejecución opcional"
        ),
        "runtime.diagnostic.undefinedName": "Nombre no definido '{name}'.",
        "runtime.diagnostic.undefinedNameHint": "Declara el nombre antes de usarlo.",
        "runtime.diagnostic.notCallable": "El objeto de tipo '{type_name}' no se puede llamar.",
        "runtime.diagnostic.notCallableHint": (
            "Llama a un valor de función o quita los paréntesis de llamada."
        ),
        "runtime.unexpectedFailure": "Error de ejecución inesperado; se omitieron los detalles.",
        "parser.diagnostic.unsupportedFnKeyword": "La palabra clave 'fn' no es compatible con Sona.",
        "parser.diagnostic.unsupportedFnKeywordHint": "Usa 'func' para declarar una función.",
        "setup.azure.cliFailure": "Falló la llamada a Azure CLI: {detail}",
        "setup.azure.parseFailure": "No se pudo interpretar el JSON de Azure CLI: {detail}",
        "setup.azure.loginStarting": "[INFO] Iniciando sesión en Azure.",
        "setup.azure.loginFailed": (
            "Falló el inicio de sesión de Azure. Ejecuta 'az login' e inténtalo de nuevo."
        ),
        "setup.azure.noAccount": "No se encontró {label} en tu cuenta de Azure.",
        "setup.azure.accountLabel": "una cuenta de Azure OpenAI",
        "setup.azure.selectAccount": "Selecciona {label}:",
        "setup.azure.chooseNumber": "Escribe un número del 1 al {count}: ",
        "setup.azure.invalidSelection": "Selección no válida. Inténtalo de nuevo.",
        "setup.azure.keysFailed": "No se pudieron obtener las claves de la cuenta seleccionada.",
        "setup.azure.manualTitle": "[INFO] Configuración manual de Azure OpenAI",
        "setup.azure.manualIntro": (
            "Necesitarás el punto de conexión de Azure OpenAI, la clave API y el nombre "
            "de implementación."
        ),
        "setup.azure.endpointPrompt": "Punto de conexión de Azure OpenAI: ",
        "setup.azure.endpointRequired": "[ERROR] Se requiere el punto de conexión.",
        "setup.azure.apiKeyPrompt": "Clave API: ",
        "setup.azure.apiKeyRequired": "[ERROR] Se requiere la clave API.",
        "setup.azure.deploymentPrompt": "Nombre de implementación [{deployment}]: ",
        "setup.plannedConfiguration": "Configuración prevista:",
        "setup.azure.endpointLabel": "  Punto de conexión: {endpoint}",
        "setup.azure.deploymentLabel": "  Implementación: {deployment}",
        "setup.dryRun": "[INFO] Simulación: no se guardarán cambios.",
        "setup.configWritten": "[OK] Configuración de usuario guardada: {path}",
        "setup.configUnsafe": (
            "[ERROR] No se reemplazará un archivo de configuración de usuario que sea "
            "un enlace o no sea un archivo normal."
        ),
        "setup.envUpdated": "[OK] Se actualizó el .env del espacio de trabajo: {path}",
        "setup.envUnsafe": (
            "[ERROR] No se actualizará un .env del espacio de trabajo que sea un enlace "
            "o no sea un archivo normal."
        ),
        "setup.azure.keyNotPersisted": (
            "[INFO] La clave API no se guardó. Usa el entorno del proceso o vuelve a "
            "ejecutar con --write-env-secret."
        ),
        "setup.azure.manualComplete": "[OK] Configuración manual de Azure completada.",
        "setup.local.manualTitle": "[INFO] Configuración manual de IA local",
        "setup.local.manualIntro": "Esto usa un modelo de Ollama que ya está descargado.",
        "setup.local.modelPrompt": "Modelo de Ollama [{model}]: ",
        "setup.local.ollamaUnavailable": (
            "[ERROR] Ollama no está en ejecución o no se puede acceder."
        ),
        "setup.local.runtimeDetail": "        Detalle: {detail}",
        "setup.local.startOllama": "        Inicia Ollama y vuelve a ejecutar: sona setup manual",
        "setup.local.modelMissing": "[ERROR] El modelo '{model}' no está instalado en Ollama.",
        "setup.local.modelPullSona": "        Descárgalo con: sona ai-model pull --model {model}",
        "setup.local.modelPullOllama": "        O ejecuta: ollama pull {model}",
        "setup.local.providerLabel": "  Proveedor: Ollama",
        "setup.local.hostLabel": "  Servidor: {host}",
        "setup.local.modelLabel": "  Modelo: {model}",
        "setup.local.manualComplete": "[OK] Configuración manual de IA local completada.",
        "setup.manualTitle": "[INFO] Configuración manual de Sona AI",
        "setup.providerPrompt": "Proveedor [azure/local] (Enter para Azure): ",
        "setup.azure.cliMissing": "[ERROR] No se encontró Azure CLI. Instálalo desde https://aka.ms/azcli.",
        "setup.azure.useManual": "        O usa: sona setup manual",
        "setup.azure.cliNotWorking": "[ERROR] Azure CLI no está disponible o no funciona.",
        "setup.azure.installOrManual": (
            "        Instálalo desde https://aka.ms/azcli o usa: sona setup manual"
        ),
        "setup.error": "[ERROR] {detail}",
        "setup.azure.failureDetailsWithheld": (
            "[ERROR] La configuración de Azure falló de forma segura; se omitieron los detalles."
        ),
        "setup.azure.accountIncomplete": (
            "[ERROR] A la cuenta seleccionada le falta el nombre o el grupo de recursos."
        ),
        "setup.azure.endpointMissing": (
            "[ERROR] La cuenta seleccionada no tiene un punto de conexión visible."
        ),
        "setup.azure.apiKeyMissing": "[ERROR] No se pudo obtener una clave API.",
        "setup.azure.complete": "[OK] Configuración de Azure completada.",
        "cli.help.setup.targets": "Destinos de configuración",
        "cli.setup.targetMissing": (
            "[ERROR] Falta el destino de configuración o no es válido. Prueba:"
        ),
        "cli.setup.azureExample": "   sona setup azure  (con Azure CLI)",
        "cli.setup.manualExample": "   sona setup manual  (entrada manual)",
        "cli.setup.loadFailure": (
            "[ERROR] Sona setup no está disponible. Comprueba la instalación y vuelve a intentarlo."
        ),
        "cli.help.setup.azure": "Configurar Azure OpenAI para Sona",
        "cli.help.setup.manual": "Configuración manual de Azure OpenAI (sin Azure CLI)",
        "cli.help.setup.dryRun": "No escribir archivos",
        "cli.help.setup.workspace": "Directorio del espacio de trabajo cuyo .env se actualizará",
        "cli.help.setup.manualMode": "Configuración manual sin Azure CLI",
        "cli.help.setup.writeEnvSecret": (
            "Permitir explícitamente guardar la clave del proveedor en el .env del "
            "espacio de trabajo"
        ),
        "cli.help.epilog": (
            "Empieza con una ejecución normal (sin recibo de Proof Mode):\n"
            "  sona run hello.sona\n"
            "  sona hello.sona\n\n"
            "Crea y verifica evidencia de ejecución Native:\n"
            "  sona proof hello.sona --receipt hello.sproof --engine native\n"
            "  sona proof verify hello.sproof\n"
            "  sona proof inspect hello.sproof\n\n"
            "Añade una política local al proyecto y una base de confianza:\n"
            "  sona guardian init --project-root .\n"
            "  sona guardian check --project-root .\n"
            "  sona guardian explain --project-root .\n\n"
            "Guía: https://github.com/Bryantad/Sona/tree/main/docs/getting-started"
        ),
        "cli.help.locale": "Selecciona el idioma de los mensajes visibles (en, es, ja, zh-CN)",
        "cli.help.usage": "uso: ",
        "cli.help.typesStatus": "Muestra la configuración de tipos efectiva y termina",
        "cli.help.commands": "Comandos disponibles",
        "cli.help.positionalArguments": "Argumentos posicionales",
        "cli.help.optionalArguments": "Opciones",
        "cli.help.showHelp": "Muestra esta ayuda y termina",
        "cli.help.showVersion": "Muestra la versión del programa y termina",
        "cli.help.command.run": "Ejecuta un archivo Sona sin crear un recibo de Proof Mode",
        "cli.help.command.check": "Comprueba la sintaxis de Sona",
        "cli.help.command.format": "Da formato al código de Sona",
        "cli.help.run.file": "Archivo Sona que se ejecutará",
        "cli.help.run.json": (
            "Devuelve los flujos de ejecución y los diagnósticos estructurados en JSON"
        ),
        "cli.help.run.safe": "Activa el modo seguro",
        "cli.help.run.compatibility": (
            "Modo de compatibilidad del frontend; auto conserva el comportamiento "
            "de respaldo heredado"
        ),
        "cli.help.run.debug": "Activa la salida de depuración",
        "cli.run.debug.executing": "[DEBUG] Ejecutando: {file}",
        "cli.pythonExecution.failure": (
            "La ejecución del script de Python falló; se omitieron los detalles de la excepción."
        ),
        "cli.run.debug.safeMode": "Modo seguro: {state}",
        "cli.run.debug.enabled": "activado",
        "cli.run.debug.disabled": "desactivado",
        "cli.run.debug.typeChecking": "Comprobación de tipos: {mode}",
        "cli.run.debug.executionCompleted": "[OK] Ejecución completada. Resultado: {result}",
        "cli.run.receiptWriteFailed": (
            "[WARN] No se pudo escribir el recibo de ejecución; "
            "el resultado del programa no cambió."
        ),
        "cli.run.summary.title": "[Resumen de ejecución]",
        "cli.run.summary.file": "archivo: {file}",
        "cli.run.summary.interpreter": "intérprete: {variant} ({name})",
        "cli.run.summary.safeMode": "modo seguro: {state}",
        "cli.run.summary.duration": "duración: {duration}",
        "cli.run.summary.statements": (
            "instrucciones: {statements} (bloques de Python: {python_blocks}, "
            "exportaciones de Python: {python_exports})"
        ),
        "cli.run.summary.fallback": "alternativa: {reason}",
        "cli.run.summary.hint": "sugerencia: {hint}",
        "cli.run.summary.types": "tipos: {mode} (errores={errors}, advertencias={warnings})",
        "cli.run.summary.capabilities": "capacidades {entries}",
        "cli.run.summary.lastResult": "último resultado: {result}",
        "cli.help.run.errors": "Modo de salida de errores (explain|trace|both)",
        "cli.help.run.types": (
            "Modo de comprobación de tipos (off|warn|on). Anula la variable de "
            "entorno SONA_TYPES"
        ),
        "cli.help.run.typesLog": (
            "Controla el nivel de detalle del registro de comprobación de tipos "
            "(all|errors|silent)"
        ),
        "cli.help.run.summary": "Imprime un resumen estructurado de la ejecución al terminar",
        "cli.help.run.receipt": "Escribe un recibo de ejecución JSON en esta ruta",
        "cli.help.run.receiptEnv": (
            "Clave de variable de entorno que se incluirá en el recibo (repetible)"
        ),
        "cli.help.check.file": "Archivo Sona que se comprobará",
        "cli.help.check.format": "Selecciona el formato de salida (text o json)",
        "cli.help.format.file": "Archivo Sona al que dar formato",
        "cli.help.transpile.file": "Archivo Sona que se va a transpilar",
        "cli.help.transpile.output": "Archivo de salida",
        "cli.help.transpile.coreOnly": (
            "Emite solo la sintaxis principal (omite los ayudantes cognitivos/de IA)"
        ),
        "cli.help.profile.summary": "Analiza la estructura del código Sona sin ejecutar el programa",
        "cli.help.profile.file": "Archivo Sona para análisis estático",
        "cli.help.profile.aiInsights": "Genera información con IA",
        "cli.profile.staticStart": "[INFO] Analizando código Sona (solo análisis estático): {file}",
        "cli.profile.staticTitle": "[RESULTADOS] Perfil estático del código",
        "cli.profile.file": "   Archivo: {file}",
        "cli.profile.analysisTime": "   Tiempo de análisis: {seconds:.6f}s",
        "cli.profile.notExecuted": "   El programa Sona no se ejecutó.",
        "cli.benchmark.staticStart": "[INFO] Midiendo solo el análisis estático: {file}",
        "cli.benchmark.staticTitle": "[RESULTADOS] Prueba del analizador estático ({iterations} iteraciones):",
        "cli.benchmark.comparisonUnavailable": "No hay datos históricos; no se compararon versiones.",
        "cli.help.benchmark.summary": "Mide el análisis estático; no ejecuta el programa Sona",
        "cli.help.benchmark.file": "Archivo Sona cuyo análisis estático se medirá",
        "cli.help.benchmark.compareVersions": "Indica que no hay datos históricos de comparación disponibles",
        "cli.help.benchmark.aiRecommendations": (
            "Obtén recomendaciones de rendimiento con IA"
        ),
        "cli.help.suggest.file": "Archivo Sona que se analizará",
        "cli.help.suggest.cognitive": "Enfoca las sugerencias en programación cognitiva",
        "cli.help.suggest.performance": "Enfoca las sugerencias en rendimiento",
        "cli.help.suggest.accessibility": "Enfoca las sugerencias en accesibilidad",
        "cli.help.suggest.ai": (
            "Usa el backend de IA configurado; el análisis local rápido es el predeterminado"
        ),
        "cli.help.suggest.format": "Formato de salida",
        "cli.help.suggest.provider": "Identificador del proveedor que se usará",
        "cli.help.suggest.model": "Identificador del modelo que se usará",
        "cli.help.explain.file": "Archivo Sona que se explicará",
        "cli.help.explain.style": "Estilo de explicación",
        "cli.help.explain.format": "Formato de salida",
        "cli.help.explain.provider": "Identificador del proveedor que se usará",
        "cli.help.explain.model": "Identificador del modelo que se usará",
        "cli.help.explain.ai": (
            "Usa el backend de IA configurado; el análisis local rápido es el predeterminado"
        ),
        "cli.help.workflow.description": (
            "Consulta el estado persistente del flujo de trabajo "
            "sin reanudarlo"
        ),
        "cli.help.workflow.list": "Lista las instantáneas de flujos de trabajo validadas",
        "cli.workflow.list.empty": "No hay flujos de trabajo persistidos.",
        "cli.workflow.inspect.title": "Flujo de trabajo {workflow_id}",
        "cli.workflow.inspect.state": "Estado      {state}",
        "cli.workflow.inspect.progress": "Progreso    {completed}/{total} pasos",
        "cli.workflow.inspect.progressValue": "{completed}/{total} pasos",
        "cli.workflow.inspect.task": "Tarea {task_id}  {state}",
        "cli.workflow.inspect.step": "  {operation}  {state}",
        "cli.workflow.error.unknownId": "[ERROR] ID de flujo de trabajo desconocido.",
        "cli.workflow.error.commandRequired": (
            "[ERROR] Falta el comando del flujo de trabajo. Usa list o inspect."
        ),
        "cli.workflow.error.unavailable": (
            "[ERROR] La inspección del flujo de trabajo no está disponible."
        ),
        "cli.workflow.error.unavailableHint": (
            "  sugerencia: Comprueba el acceso y la integridad del diario de flujos de trabajo, "
            "y vuelve a intentarlo."
        ),
        "cli.model.health.available": "disponible",
        "cli.model.health.unavailable": "no disponible",
        "cli.model.health.disabled": "desactivado",
        "cli.model.health.configured": "configurado",
        "cli.model.health.unsupported": "Este proveedor no está habilitado en esta versión.",
        "cli.model.health.descriptorDisabled": "El descriptor está desactivado.",
        "cli.model.health.deterministicReady": "El proveedor determinista local está listo.",
        "cli.model.health.ollamaReady": "Ollama está en ejecución y el modelo está instalado.",
        "cli.model.health.ollamaMissing": "Ollama está detenido o falta el modelo. La descarga requiere una acción explícita.",
        "cli.model.health.pathExists": "La ruta local configurada existe.",
        "cli.model.health.pathMissing": "La ruta local configurada no existe.",
        "cli.model.health.endpointPresent": "El punto de conexión está configurado. No se envió ninguna solicitud.",
        "cli.model.health.endpointMissing": "Falta la configuración del punto de conexión requerido.",
        "cli.model.commandFailed": "[ERROR] No se pudo completar el comando del modelo.",
        "cli.model.commandFailedHint": (
            "  sugerencia: Comprueba la entrada del modelo o el acceso al registro y vuelve a intentarlo."
        ),
        "cli.govern.commandFailed": "[ERROR] No se pudo completar el comando de gobernanza.",
        "cli.govern.commandFailedHint": (
            "  sugerencia: Comprueba el archivo de políticas y el acceso al espacio de trabajo, "
            "y vuelve a intentarlo."
        ),
        "cli.enhanced.commandFailed": (
            "[ERROR] El comando falló. Comprueba la entrada y la configuración; "
            "se ocultan los detalles sensibles."
        ),
        "cli.enhanced.aiOutputUnavailable": (
            "[AVISO] El resultado opcional de IA no está disponible; "
            "se ocultan los detalles sensibles."
        ),
        "cli.enhanced.usage.profile": "Uso: sona profile <file.sona> [--ai-insights]",
        "cli.enhanced.usage.benchmark": "Uso: sona benchmark <file.sona> [--compare-versions] [--ai-recommendations]",
        "cli.enhanced.usage.suggest": "Uso: sona suggest <file.sona> [--cognitive] [--performance] [--accessibility] [--ai]",
        "cli.enhanced.usage.explain": "Uso: sona explain <file.sona> [--style simple|detailed|cognitive] [--ai]",
        "cli.enhanced.fileNotFound": "[ERROR] No se encontró el archivo: {file}",
        "cli.enhanced.installHint": "        Instala transformers/torch o define SONA_AI_BACKEND=ollama e inicia Ollama.",
        "cli.enhanced.aiInsightsUnavailable": "[AVISO] No hay dependencias para generar información con IA.",
        "cli.enhanced.aiRecommendationsUnavailable": "[AVISO] No hay dependencias para generar recomendaciones de IA.",
        "cli.enhanced.modeAI": "IA",
        "cli.enhanced.modeLocal": "local",
        "cli.enhanced.suggest.start": "[INFO] Generando sugerencias {mode} para: {file}",
        "cli.enhanced.explain.start": "[INFO] Explicando código ({mode}): {file}",
        "cli.enhanced.style": "Estilo: {style}",
        "cli.enhanced.profile.analysisHeading": "[ANÁLISIS] Análisis del código:",
        "cli.enhanced.profile.lines": "   Líneas de código: {count}",
        "cli.enhanced.profile.functions": "   Funciones: {count}",
        "cli.enhanced.profile.classes": "   Clases: {count}",
        "cli.enhanced.profile.loops": "   Bucles: {count}",
        "cli.enhanced.profile.conditionals": "   Condicionales: {count}",
        "cli.enhanced.profile.cognitiveKeywords": "   Palabras clave cognitivas: {count}",
        "cli.enhanced.insights.heading": "[IA] Análisis:",
        "cli.enhanced.insights.performance": "   Rendimiento: {suggestion}...",
        "cli.enhanced.insights.goodPatterns": "   [OK] Buen uso de patrones de programación cognitiva",
        "cli.enhanced.insights.addKeywords": "   [SUGERENCIA] Considera añadir palabras clave cognitivas para mejorar la accesibilidad",
        "cli.enhanced.benchmark.average": "   Tiempo medio: {seconds:.4f}s",
        "cli.enhanced.benchmark.minimum": "   Tiempo mínimo: {seconds:.4f}s",
        "cli.enhanced.benchmark.maximum": "   Tiempo máximo: {seconds:.4f}s",
        "cli.enhanced.benchmark.consistency": "   Consistencia: {percent:.1f}%",
        "cli.enhanced.recommendations.heading": "[IA] Recomendaciones de rendimiento:",
        "cli.enhanced.recommendations.wellOptimized": "   El código parece estar bien optimizado",
        "cli.enhanced.performance.unavailable": "El análisis de rendimiento no está disponible",
        "cli.enhanced.category.cognitive": "Cognición",
        "cli.enhanced.category.performance": "Rendimiento",
        "cli.enhanced.category.accessibility": "Accesibilidad",
        "cli.enhanced.category.other": "Otros",
        "cli.enhanced.suggestions.heading": "\n[SUGERENCIA] Sugerencias de {category}:",
        "cli.enhanced.suggestions.empty": "[INFO] No se generaron sugerencias.",
        "cli.enhanced.static.wrapLongLines": "Divide las líneas largas para facilitar la lectura en paneles estrechos del editor.",
        "cli.enhanced.static.descriptiveNames": "Usa nombres descriptivos con separadores para conceptos de varias palabras.",
        "cli.enhanced.static.addComments": "Añade comentarios breves para las secciones de configuración, transformación y salida.",
        "cli.enhanced.static.noAccessibilityIssues": "El análisis estático no encontró problemas evidentes de accesibilidad.",
        "cli.enhanced.explanation.intro": "Este código realiza una tarea de programación en Sona.",
        "cli.enhanced.explanation.definedFunctions": "Define funciones: {names}.",
        "cli.enhanced.explanation.imports": "Importa uno o más módulos antes de ejecutar el trabajo principal.",
        "cli.enhanced.explanation.prints": "Muestra resultados para el usuario.",
        "cli.enhanced.explanation.returns": "Al menos una función devuelve un valor calculado.",
        "cli.enhanced.explanation.conditionalLogic": "Incluye lógica de decisión condicional.",
        "cli.enhanced.explanation.loopLogic": "Repite trabajo mediante un bucle.",
        "cli.enhanced.explanation.structure": "Estructura del código:",
        "cli.enhanced.explanation.lines": "- {count} línea(s) con contenido",
        "cli.enhanced.explanation.functionCount": "- {count} definición(es) de función",
        "cli.enhanced.explanation.loopCount": "- {count} bucle(s)",
        "cli.enhanced.explanation.conditionalCount": "- {count} rama(s) condicional(es)",
        "cli.enhanced.explanation.commentMarkers": "- {count} marcador(es) de comentario",
        "cli.enhanced.explanation.cognitiveNotes": "Notas cognitivas:",
        "cli.enhanced.cognitive.breakSections": "Divide el archivo en secciones más pequeñas o funciones auxiliares para facilitar la revisión.",
        "cli.enhanced.cognitive.groupFunctions": "Agrupa las funciones relacionadas para que cada sección tenga un propósito claro.",
        "cli.enhanced.cognitive.addComments": "Añade comentarios breves en los pasos menos obvios para reducir la carga cognitiva.",
        "cli.enhanced.cognitive.addNote": "Considera añadir una nota breve think/focus cerca de la lógica más importante.",
        "cli.enhanced.cognitive.nameIntermediates": "Nombra claramente los valores intermedios antes de las ramas o bucles complejos.",
        "cli.enhanced.cognitive.none": "No se encontraron sugerencias cognitivas prioritarias.",
        "cli.enhanced.cognitive.analysisHeading": "[COGNICIÓN] Análisis cognitivo:",
        "cli.enhanced.cognitive.complexity": "   Complejidad: {value}",
        "cli.enhanced.cognitive.suggestions": "   Sugerencias: {items}",
        "cli.enhanced.performance.reviewLoops": "Revisa si los bucles repiten trabajo que podría calcularse una sola vez.",
        "cli.enhanced.performance.focusImports": "Limita las importaciones para que el trabajo de inicio sea predecible.",
        "cli.enhanced.performance.profileFirst": "Mide la ruta más lenta antes de optimizar; este archivo podría beneficiarse de la creación de perfiles.",
        "cli.enhanced.performance.none": "El análisis estático no encontró problemas evidentes de rendimiento.",
        "cli.help.workflow.inspect": "Inspecciona una instantánea de flujo de trabajo",
        "cli.help.workflow.root": "Raíz del diario de flujos de trabajo (predeterminado: .sona)",
        "cli.help.workflow.id": "Identificador de la instantánea del flujo de trabajo",
        "cli.help.workflow.format": "Formato de salida",
        "cli.help.service.description": (
            "Inspecciona la capacidad del servicio supervisado "
            "en el proceso actual"
        ),
        "cli.help.service.status": "Explica el estado visible del servicio en tiempo de ejecución",
        "cli.help.service.format": "Formato de salida",
        "cli.service.statusDetail": (
            "El estado de ServiceSupervisor es local al proceso; este comando independiente "
            "no puede observar servicios propiedad de otro proceso."
        ),
        "cli.help.runtime.description": (
            "Inspecciona el estado de modelos, flujos de trabajo, "
            "servicios y confianza"
        ),
        "cli.help.runtime.status": "Muestra un resumen de solo lectura del entorno de ejecución",
        "cli.help.runtime.format": "Formato de salida",
        "cli.runtime.status": "Entorno de ejecución: {status}",
        "cli.runtime.models": "Modelos: {count} registrados",
        "cli.runtime.directGgufModels": (
            "Modelos GGUF directos: {count} registrados; el estado de carga no se puede "
            "observar desde este proceso"
        ),
        "cli.runtime.workflows": "Flujos de trabajo: {persisted} persistidos, {active} activos",
        "cli.runtime.services": "Servicios: {status} (solo el proceso actual)",
        "cli.runtime.guardian": "Guardian: local al proyecto; consulta con `sona guardian check`.",
        "cli.runtime.proof": "Proof: recibos schema-1 por ejecución.",
        "cli.runtime.statusUnavailable": (
            "[ERROR] El estado del entorno de ejecución no está disponible."
        ),
        "cli.runtime.statusUnavailableHint": (
            "  sugerencia: Comprueba la instalación con `sona doctor` y vuelve a intentarlo."
        ),
        "cli.runtime.statusManifestCountLimit": (
            "[ERROR] El directorio de manifiestos de modelos supera el límite de {count} manifiestos."
        ),
        "cli.runtime.statusManifestByteLimit": (
            "[ERROR] Un manifiesto de modelo supera el límite de {limit} bytes."
        ),
        "cli.runtime.statusManifestAggregateLimit": (
            "[ERROR] El directorio de manifiestos de modelos supera el límite total de {limit} bytes."
        ),
        "cli.runtime.statusManifestLimitHint": (
            "  sugerencia: Reduce los manifiestos de modelos del espacio de trabajo y vuelve a intentarlo."
        ),
        "cli.service.statusUnavailable": "[ERROR] El estado del servicio no está disponible.",
        "cli.service.statusUnavailableHint": (
            "  sugerencia: Reinicia el proceso de Sona y vuelve a consultar el estado."
        ),
        "cli.help.govern.description": "Valida y explica la política de gobernanza",
        "cli.help.govern.validate": "Valida la política de gobernanza",
        "cli.help.govern.policyPath": "Ruta al archivo de política",
        "cli.help.govern.check": "Comprueba una tarea con la política de gobernanza",
        "cli.help.govern.explain": "Explica la decisión de política para una tarea",
        "cli.help.govern.task": "Tarea que se evaluará",
        "cli.help.govern.provider": "Identificador del proveedor que se evaluará",
        "cli.help.govern.model": "Identificador del modelo que se evaluará",
        "cli.help.govern.capability": "Identificador de la capacidad solicitada",
        "cli.help.govern.format": "Formato de salida",
        "cli.help.govern.audit": "Lista eventos de auditoría",
        "cli.help.govern.last": "Número máximo de eventos que se mostrarán",
        "cli.help.govern.showPolicy": "Muestra la política de gobernanza activa",
        "cli.help.info.aiStatus": "Muestra el estado de las funciones de IA",
        "cli.help.command.transpile": "Transpila Sona a Python",
        "cli.help.command.proof": "Genera, inspecciona y verifica recibos de Proof Mode",
        "cli.proof.commandRequired": (
            "[ERROR] Falta el comando de Proof. Prueba: sona proof --help"
        ),
        "cli.proof.commandFailure": (
            "[ERROR] No se pudo completar el comando Proof de forma segura."
        ),
        "cli.doctor.commandFailure": (
            "[ERROR] El diagnóstico del sistema falló de forma segura."
        ),
        "cli.buildInfo.commandFailure": (
            "[ERROR] La información de compilación no está disponible."
        ),
        "cli.perfLog.commandFailure": (
            "[ERROR] No se pudo registrar el evento de rendimiento de forma segura."
        ),
        "cli.perfLog.disabled": (
            "[INFO] El registro de rendimiento está desactivado "
            "(establece SONA_PERF_LOGS=1). No se escribió ningún archivo."
        ),
        "cli.perfLog.logged": (
            "[OK] Evento de rendimiento '{event}' registrado en {directory}"
        ),
        "cli.guardian.commandRequired": (
            "[ERROR] Falta el comando de Guardian. Prueba: sona guard --help"
        ),
        "cli.guardian.proofCommandRequired": (
            "[ERROR] Falta el comando de Proof de Guardian. "
            "Prueba: sona guardian proof --help"
        ),
        "cli.help.command.guardian": (
            "Aplica políticas locales de proyecto y comprobaciones de línea base "
            "a flujos de trabajo confiables"
        ),
        "cli.help.command.doctor": "Diagnostica la preparación del entorno y las funciones",
        "cli.help.command.examples": "Lista o ejecuta ejemplos incluidos y verificados",
        "cli.help.command.learn": "Explora lecciones o practica explícitamente con el entorno real",
        "cli.help.examples.json": "Emite la lista de ejemplos en JSON",
        "cli.help.examples.run": "Ejecuta un ejemplo incluido en un espacio de trabajo temporal",
        "cli.help.examples.name": "Nombre del ejemplo incluido",
        "cli.help.examples.runJson": "Emite el resultado del ejemplo en JSON",
        "cli.examples.title": "Ejemplos de Sona",
        "cli.learn.title": "Aprender Sona",
        "cli.examples.run": "Ejecutar: {command}",
        "cli.examples.evidence": "Los ejemplos de Python no generan evidencia de Native. Los ejemplos de Native requieren la versión correspondiente de Native Core.",
        "cli.learn.explore": "Explorar: {command}",
        "cli.learn.practice": "Practicar: {command}",
        "cli.learn.familiarity": "La familiaridad es un registro local y editable de la práctica, no una puntuación de dominio.",
        "cli.examples.example": "Ejemplo",
        "cli.examples.checks": "Comprobaciones",
        "cli.examples.workspace": "Espacio de trabajo",
        "cli.examples.temporary": "temporal",
        "cli.examples.output": "Salida del programa",
        "cli.examples.integrity": "La validez del recibo indica coherencia interna. No autentica al emisor ni constituye una atestación remota.",
        "cli.learn.progress": "Progreso",
        "cli.learn.recorded": "guardado localmente",
        "cli.learn.notRecorded": "sin registrar",
        "cli.learn.progressRule": "Al superar la práctica se registra learning, no el dominio del tema. Se conserva el estado comfortable.",
        "cli.help.learn.topic": "Tema de la lección o 'run' para ejecutar la práctica",
        "cli.help.learn.lesson": "Tema después de 'run'",
        "cli.help.learn.json": "Emite el resultado de la lección o práctica en JSON",
        "cli.help.learn.projectRoot": (
            "Proyecto existente para guardar el progreso de práctica explícita"
        ),
        "cli.help.learn.noProfile": "No leer ni escribir el estado de aprendizaje",
        "cli.help.learn.mode": "Modo de orientación de la lección",
        "cli.help.command.why": "Explica un diagnóstico con el catálogo sin conexión de Sona Guide",
        "cli.help.why.command": (
            "Explica un diagnóstico usando el catálogo sin conexión de Sona Guide"
        ),
        "cli.help.why.diagnosticId": "Identificador exacto impreso por Sona",
        "cli.help.why.mode": "Anula el modo de orientación del proyecto",
        "cli.help.why.style": "Anula el estilo de explicación del proyecto",
        "cli.help.why.projectRoot": "Directorio del proyecto para leer .sona/learning.json",
        "cli.help.why.noProfile": "Ignora el perfil de aprendizaje local del proyecto",
        "cli.help.why.json": "Emite la respuesta Guide schema-1",
        "cli.help.command.fix": (
            "Previsualiza o aplica ediciones deterministas al código fuente de Sona"
        ),
        "cli.guide.sourceReadWriteError": (
            "No se pudo leer ni escribir el archivo fuente."
        ),
        "cli.guide.sourceReadError": "No se pudo leer el archivo fuente.",
        "cli.guide.sourceReadHint": (
            "  sugerencia: Comprueba que el archivo exista y sea accesible."
        ),
        "cli.help.fix.command": (
            "Previsualiza o aplica ediciones deterministas al código fuente de Sona"
        ),
        "cli.help.fix.file": "Archivo fuente Sona que se inspeccionará",
        "cli.help.fix.rule": (
            "Regla de corrección que se ejecutará; auto usa todas las reglas seguras "
            "con contexto disponible"
        ),
        "cli.help.fix.diagnosticJson": "Ruta al JSON de diagnóstico canónico, o - para stdin",
        "cli.help.fix.diagnosticId": (
            "Identificador de diagnóstico canónico para correcciones basadas en código fuente"
        ),
        "cli.help.fix.name": "Nombre no definido indicado por el diagnóstico",
        "cli.help.fix.message": "Mensaje de diagnóstico canónico",
        "cli.help.fix.line": "Línea inicial del diagnóstico, empezando en 1",
        "cli.help.fix.column": "Columna inicial del diagnóstico, empezando en 1",
        "cli.help.fix.endLine": "Línea final del diagnóstico, empezando en 1",
        "cli.help.fix.endColumn": "Columna final del diagnóstico, empezando en 1",
        "cli.help.fix.legacyCode": "Código heredado E####, si está disponible",
        "cli.help.fix.apply": (
            "Escribe las ediciones de vista previa si las comprobaciones de vigencia pasan"
        ),
        "cli.help.fix.projectRoot": (
            "Directorio del proyecto para actualizar el aprendizaje tras una corrección correcta"
        ),
        "cli.help.fix.noProfileUpdate": (
            "No actualizar .sona/learning.json tras una corrección determinista correcta"
        ),
        "cli.help.fix.json": "Emite la respuesta schema-1 de corrección de Guide",
        "cli.help.command.focus": (
            "Agrupa diagnósticos canónicos con reglas deterministas de Focus Mode"
        ),
        "cli.help.focus.command": (
            "Agrupa diagnósticos canónicos con reglas deterministas de Focus Mode"
        ),
        "cli.help.focus.file": "Archivo fuente Sona que se comprobará",
        "cli.help.focus.density": "Densidad de diagnósticos para la presentación",
        "cli.focus.sourceRequired": "Focus Mode necesita un archivo fuente o un JSON de diagnóstico.",
        "cli.focus.sourceRequiredHint": "Indica un archivo .sona o usa --diagnostics-json.",
        "cli.help.focus.diagnosticsJson": "Ruta al JSON de diagnóstico canónico, o - para stdin",
        "cli.help.focus.projectRoot": "Directorio del proyecto para leer .sona/learning.json",
        "cli.help.focus.noProfile": "Ignora el perfil de aprendizaje local del proyecto",
        "cli.help.focus.json": "Emite la respuesta Focus schema-1",
        "cli.help.command.guide": (
            "Administra las preferencias deterministas de Sona Guide y el aprendizaje"
        ),
        "cli.guide.commandRequired": "SONA-GUIDE-002: Falta el comando de Sona Guide.",
        "cli.guide.commandRequiredHint": (
            "  sugerencia: Prueba `sona guide profile --help`."
        ),
        "cli.help.guide.command": (
            "Administra las preferencias deterministas de Sona Guide y el aprendizaje"
        ),
        "cli.help.guide.commands": "Comandos de Sona Guide",
        "cli.help.guide.request": (
            "Lee una solicitud JSON schema-1 sin conexión de Guide desde stdin"
        ),
        "cli.help.guide.sharedJson": "Emite el JSON compartido por el editor y la CLI",
        "cli.help.guide.fact": (
            "Explica hechos comprobados sin cambiar la evidencia ni el estado del proyecto"
        ),
        "cli.help.guide.projectRoot": "Directorio del proyecto que contiene .sona/learning.json",
        "cli.help.guide.profileJson": "Emite la respuesta del perfil Guide schema-1",
        "cli.help.guide.profile": "Muestra o actualiza el perfil de Sona Guide del proyecto",
        "cli.help.guide.profileActions": "Acciones del perfil",
        "cli.help.guide.profileShow": "Muestra el perfil efectivo de Sona Guide",
        "cli.help.guide.profileSet": "Establece preferencias de orientación explícitas",
        "cli.help.guide.profileReset": (
            "Restablece el perfil de Guide a los valores predeterminados documentados"
        ),
        "cli.help.guide.profileLearn": "Registra la familiaridad explícita con un concepto",
        "cli.help.guide.concept": "Identificador del concepto en minúsculas, como variables",
        "cli.help.guide.familiarity": "Familiaridad con el concepto que se registrará",
        "cli.guide.unknownDiagnostic": "Sona Guide no tiene una explicación para este identificador de diagnóstico.",
        "cli.guide.unknownDiagnosticHint": "Usa el identificador exacto del diagnóstico de Sona. El diagnóstico original sigue siendo la referencia.",
        "cli.guide.noDeterministicFix": "Sona Guide no encontró una corrección determinista para esta entrada.",
        "cli.guide.noDeterministicFixHint": "Indica la ubicación exacta del diagnóstico o revisa el código manualmente.",
        "guide.selection.title": "Sona Guide - Selección",
        "guide.selection.staticNote": "Explicación estática; no se ejecutó ningún programa.",
        "guide.selection.noReviewedConcept": (
            "Guide solo dispone de explicaciones revisadas para algunas construcciones "
            "del lenguaje. Prueba a seleccionar una variable, condición, bucle, función, "
            "colección o instrucción de importación."
        ),
        "cli.help.command.demo": "Ejecuta un programa de demostración de funciones integrado",
        "cli.help.demo.scenario": "Elige el escenario de demostración que se ejecutará",
        "cli.help.demo.summary": "Muestra un resumen estructurado al terminar la demostración",
        "cli.demo.summary.title": "[Resumen de demostración]",
        "cli.demo.start": "[DEMO] Ejecutando el escenario integrado '{scenario}'",
        "cli.demo.unknownScenario": "[ERROR] Escenario de demostración desconocido '{scenario}'",
        "cli.demo.executionFailed": (
            "[ERROR] La ejecución de la demostración falló; se omitieron los detalles."
        ),
        "cli.demo.output.welcome": ">>> Te damos la bienvenida a la demostración de la CLI de Sona",
        "cli.demo.output.restorePoints": "puntos de restauración",
        "cli.demo.output.microChunks": "microfragmentos",
        "cli.demo.output.localAi": "IA local",
        "cli.demo.output.highlights": "Lista de aspectos destacados:",
        "cli.demo.output.runtimeMetrics": "Métricas del runtime:",
        "cli.demo.output.totals": "Totales:",
        "cli.demo.output.totalCount": "Recuento total:",
        "cli.demo.output.clockTick": "Marca de tiempo:",
        "cli.demo.output.showcaseComplete": "¡Demostración completada!",
        "cli.demo.output.pipelineSteps": "Pasos del proceso:",
        "cli.demo.output.statsSummary": "Resumen de estadísticas:",
        "cli.demo.output.upper": "Mayúsculas: ",
        "cli.demo.output.lower": "Minúsculas: ",
        "cli.demo.output.now": "Ahora:",
        "cli.demo.output.insightsComplete": "Demostración de información completada.",
        "cli.help.demo.types": "Modo opcional de comprobación de tipos para la demostración",
        "cli.help.demo.typesLog": "Controla el nivel de detalle del registro de tipos para las demostraciones",
        "cli.help.command.profile": "Perfila la ejecución del código Sona",
        "cli.help.command.benchmark": "Mide el rendimiento de Sona",
        "cli.help.command.suggest": "Obtén sugerencias de código con IA",
        "cli.help.command.explain": "Obtén explicaciones de código con IA",
        "cli.help.command.info": "Muestra información del sistema",
        "cli.help.command.ai-model": "Administra modelos de IA locales",
        "cli.help.command.setup": "Comandos de configuración inicial",
        "cli.help.command.pkg": "Ayudas de paquetes y proyectos (manifiesto + módulos locales)",
        "cli.help.pkg.operations": "Comandos de paquetes",
        "cli.help.pkg.init": "Crea el manifiesto sona.json en el directorio actual",
        "cli.help.pkg.name": "Nombre del proyecto (por defecto, el nombre de la carpeta)",
        "cli.help.pkg.version": "Versión del proyecto (por defecto, la versión de Sona)",
        "spm.help.description": "Gestor de paquetes de Sona (solo rutas locales)",
        "spm.help.root": "Raíz del proyecto (por defecto, directorio actual)",
        "spm.help.commands": "Comandos de paquetes",
        "spm.help.showHelp": "Muestra esta ayuda y termina",
        "spm.help.init": "Crea el manifiesto sona.json",
        "spm.help.projectName": "Nombre del proyecto",
        "spm.help.projectVersion": "Versión del proyecto",
        "spm.help.add": "Agregar una dependencia de ruta local",
        "spm.help.dependencyName": "Nombre de la dependencia (nombre de importación)",
        "spm.help.dependencyPath": "Ruta local de la dependencia (archivo o carpeta)",
        "spm.help.devDependency": "Agregar como dependencia de desarrollo",
        "spm.help.install": (
            "Preparar, verificar e instalar dependencias locales de forma atómica"
        ),
        "spm.help.installDev": "Instalar también las dependencias de desarrollo",
        "spm.help.list": "Lista las dependencias",
        "spm.help.lock": "Generar sona.lock.json determinista",
        "spm.help.verify": "Verificar los paquetes instalados frente al archivo de bloqueo",
        "spm.help.catalog": "Generar el catálogo de módulos desde MANIFEST.json de stdlib",
        "spm.help.catalogOutput": "Ruta del archivo de salida",
        "spm.help.catalogVerbose": "Mostrar todos los módulos",
        "cli.help.command.repl": "Inicia el REPL interactivo",
        "cli.help.command.lock": "Genera sona.lock.json para compilaciones deterministas",
        "cli.help.command.verify": (
            "Verifica la integridad de sona.lock.json y el estado del espacio de trabajo"
        ),
        "cli.help.repl.ai": "Activa la asistencia de IA",
        "cli.repl.starting": "[INFO] Iniciando REPL de Sona...",
        "cli.repl.welcome": (
            "REPL de Sona v{version} - Escribe 'exit' para salir; ':reset' borra el estado"
        ),
        "cli.repl.reset": "[OK] Estado del REPL restablecido",
        "cli.repl.goodbye": "[BYE] ¡Adiós!",
        "cli.repl.aiEnabled": "[AI] Asistencia de IA activada",
        "cli.repl.aiEnableFailed": (
            "[WARN] No se pudo habilitar la asistencia de IA; el REPL continuará sin ella."
        ),
        "cli.repl.failed": "[ERROR] El REPL de Sona ha fallado. Reinícialo e inténtalo de nuevo.",
        "cli.repl.evaluationFailed": (
            "[ERROR] Falló la evaluación del REPL; se ocultaron los detalles."
        ),
        "cli.typesStatus.title": "=== Configuración de comprobación de tipos de Sona ===",
        "cli.typesStatus.effectiveMode": "Modo efectivo: {mode}",
        "cli.typesStatus.sourceCli": "Origen: argumento de CLI (--types={mode})",
        "cli.typesStatus.sourceEnvironment": "Origen: variable de entorno (SONA_TYPES={mode})",
        "cli.typesStatus.sourceConfig": "Origen: archivo de configuración (mode={mode})",
        "cli.typesStatus.sourceDefault": "Origen: predeterminado (OFF)",
        "cli.typesStatus.enabled": "Comprobación de tipos habilitada: {enabled}",
        "cli.typesStatus.exitOnErrors": "Salir si hay errores: {enabled}",
        "cli.typesStatus.logLevel": "Nivel de registro: {level}",
        "cli.typesStatus.logSink": "Destino del registro: stderr (JSONL)",
        "cli.typesStatus.failed": "[ERROR] No se pudo consultar la configuración de tipos.",
        "cli.info.aiStatusHeading": "\n[AI] Estado de las funciones de IA:",
        "cli.info.aiBackend": "   [OK] Backend de IA: {backend}",
        "cli.info.aiUnavailable": "   [ERROR] Funciones de IA no disponibles (faltan dependencias)",
        "cli.info.aiStatusFailed": "   [WARN] No se pudo comprobar el estado de las funciones de IA.",
        "cli.info.aiReadinessNotChecked": "   [INFO] Este comando no comprueba si el runtime de IA está listo.",
        "cli.info.title": "[SONA] Lenguaje de programación Sona",
        "cli.info.version": "   Versión: {version}",
        "cli.info.aiFeaturesVersion": "   Versión de funciones de IA: {version}",
        "cli.info.pythonVersion": "   Python: {version}",
        "cli.info.commandsHeading": "\n[HELP] Comandos:",
        "cli.help.lock.verify": "Verifica el archivo de bloqueo existente en lugar de generar uno nuevo",
        "cli.lock.verifyStarting": "[VERIFY] Verificando sona.lock.json...",
        "cli.lock.verifySucceeded": (
            "[SUCCESS] La verificación del archivo de bloqueo se completó correctamente; "
            "el espacio de trabajo coincide"
        ),
        "cli.lock.verifyFailed": (
            "[FAILED] No se pudo verificar el archivo de bloqueo; "
            "el espacio de trabajo no coincide"
        ),
        "cli.lock.generateStarting": "[LOCK] Generando sona.lock.json...",
        "cli.lock.generateSucceeded": (
            "[SUCCESS] Se generó sona.lock.json con las sumas de comprobación de los módulos"
        ),
        "cli.lock.generateFailed": "[FAILED] No se pudo generar el archivo de bloqueo",
        "cli.lock.commandFailure": "[ERROR] El comando de archivo de bloqueo falló de forma segura.",
        "cli.verify.commandFailure": "[ERROR] La verificación del archivo de bloqueo falló de forma segura.",
        "cli.help.command.keys": "Gestión de credenciales no disponible en esta distribución",
        "cli.help.keys.description": (
            "La integración de almacenamiento seguro no se incluye; "
            "las operaciones keys indican que no son compatibles."
        ),
        "cli.help.keys.operationUnsupported": (
            "No compatible en esta distribución: no se incluye "
            "almacenamiento seguro."
        ),
        "cli.help.keys.operations": "Operaciones de credenciales",
        "cli.help.keys.serviceName": "Nombre del servicio",
        "cli.keys.hiddenPrompt": "Introduce la clave API de {service}: ",
        "cli.keys.hiddenInputUnavailable": (
            "[ERROR] La entrada oculta no está disponible; se canceló la solicitud sin guardar credenciales."
        ),
        "cli.keys.operationFailed": (
            "[ERROR] Falló la operación de credenciales; se omitieron los detalles sensibles."
        ),
        "cli.keys.endpointConfigured": "Punto de conexión: configurado",
        "cli.keys.setSucceeded": (
            "[OK] Credenciales guardadas para {service}. Clave={masked_key}"
        ),
        "cli.keys.noStoredForService": (
            "[INFO] No hay credenciales guardadas para {service}"
        ),
        "cli.keys.serviceLabel": "Servicio: {service}",
        "cli.keys.noCredentialsStored": "[INFO] Aún no hay credenciales guardadas",
        "cli.keys.storedServices": "Servicios guardados:",
        "cli.keys.noApiKey": "(sin api_key)",
        "cli.keys.otherKeys": " +{count} claves adicionales",
        "cli.keys.migrationSucceeded": (
            "[OK] Migración completada. Movidas={migrated} "
            "Omitidas={skipped} Errores={errors}"
        ),
        "cli.keys.migrationLogsHint": "   Consulta los registros de migración para más detalles.",
        "cli.keys.rotated": (
            "[ROTATE] Se rotó {service}.{key_name}: {masked_key}"
        ),
        "cli.keys.missingSubcommand": (
            "[ERROR] Falta el subcomando keys o no es válido. Prueba: {commands}"
        ),
        "cli.help.keys.apiKey": "Clave API o token secreto",
        "cli.help.keys.endpoint": "Punto de conexión API personalizado / URL base",
        "cli.help.keys.rotationKey": "Nombre de clave que se rotará (predeterminado: api_key)",
        "cli.help.perfLog.event": "Nombre del evento",
        "cli.help.perfLog.durationMs": "Duración opcional en ms",
        "cli.help.perfLog.extraField": "Campo adicional key=value (repetible)",
        "cli.keys.unsupported": (
            "[UNSUPPORTED] La integración de almacenamiento seguro no se incluye "
            "en esta distribución."
        ),
        "cli.help.command.ai-plan": "No disponible en esta versión; no se genera ningún plan",
        "cli.aiCapabilities.unavailable": (
            "El comando de capacidad de IA '{command}' no está disponible. "
            "Activa SONA_ENABLE_CAPABILITIES=1 o instala los extras: "
            "pip install 'sona-lang[ai]'."
        ),
        "cli.aiCapabilities.failed": (
            "Falló el comando de capacidad de IA '{command}'; se omitieron los detalles del error."
        ),
        "cli.aiCapabilities.planUnsupported": (
            "ai-plan no está disponible en esta versión; no se generó ningún plan."
        ),
        "cli.aiCapabilities.reviewUnsupported": (
            "ai-review no está disponible en esta versión; "
            "no se produjo ninguna puntuación ni recomendación."
        ),
        "cli.help.command.ai-review": (
            "No disponible en esta versión; no se revisa ningún artefacto"
        ),
        "cli.help.aiPlan.goal": "Texto del objetivo / propósito",
        "cli.help.aiPlan.context": "Texto de contexto opcional",
        "cli.help.aiReview.file": "Archivo de artefacto que se revisará",
        "cli.help.aiReview.criteria": "Lista separada por comas",
        "cli.aiReview.fileNotFound": "[ERROR] No se encontró el archivo del artefacto: {file}",
        "cli.help.command.ai": (
            "Tareas experimentales estructuradas de inteligencia para desarrolladores"
        ),
        "cli.ai.commandRequired": (
            "[ERROR] Falta el comando de AI. Prueba: sona ai task --help"
        ),
        "cli.help.ai.description": (
            "Tareas estructuradas de inteligencia para desarrolladores "
            "en fase experimental"
        ),
        "cli.help.ai.task": "Ejecuta una tarea para desarrolladores con vista previa primero",
        "cli.help.ai.taskType": "Tipo de tarea que se ejecutará",
        "cli.help.ai.instruction": "Instrucción de la tarea",
        "cli.help.ai.file": "Ruta al archivo objetivo (se puede repetir)",
        "cli.help.ai.provider": "Identificador del proveedor de IA",
        "ai.providerFailure": (
            "Falló la solicitud al proveedor de IA seleccionado; comprueba su "
            "configuración. Se ocultan los datos sensibles."
        ),
        "ai.advancedHelperUnavailable": (
            "Este asistente avanzado de IA no está disponible en esta versión. "
            "No se realizó ninguna acción."
        ),
        "cli.ai.requestFailure": (
            "No se pudo leer o validar la solicitud de tarea de IA. Comprueba el archivo o JSON; "
            "se ocultan los detalles sensibles."
        ),
        "cli.ai.task.receiptPath": "Recibo: {path}",
        "cli.help.ai.model": "Identificador del modelo de IA",
        "cli.help.ai.request": "Lee una solicitud schema-1 desde una ruta o desde '-' para stdin",
        "cli.help.ai.format": "Formato de salida",
        "cli.help.ai.noReceipt": "Omite la escritura del recibo local de la tarea",
        "cli.help.command.workflow": (
            "Inspecciona el estado persistente del flujo de trabajo sin reanudarlo"
        ),
        "cli.help.command.service": (
            "Inspecciona la capacidad de servicios supervisados del proceso actual"
        ),
        "cli.help.command.runtime": (
            "Inspecciona el estado de modelos, flujos, servicios y confianza"
        ),
        "cli.help.command.govern": "Valida y explica la política de gobernanza",
        "cli.help.command.ai-mode": "Activa o inspecciona funciones del modo de IA local",
        "cli.help.command.probe": (
            "Ejecuta una sonda ligera de seguridad/política o inspecciona la stdlib"
        ),
        "cli.help.command.guard": "Comandos de resiliencia de proyectos con Guardian",
        "cli.help.guard.operations": "Operaciones de Guardian",
        "cli.help.guard.projectRoot": "Raíz del proyecto que se protegerá (por defecto, el directorio actual)",
        "cli.help.guard.init": "Inicializa Guardian para una raíz de proyecto",
        "cli.help.guard.status": "Muestra el estado de Guardian",
        "cli.help.guard.verify": "Detecta cambios respecto de la línea base de confianza",
        "cli.help.guard.check": "Alias de compatibilidad para la verificación de Guardian de solo lectura",
        "cli.help.guard.explain": "Explica el estado del flujo de Guardian y el siguiente paso",
        "cli.help.guard.doctor": "Muestra la preparación y el estado de la política de Guardian",
        "cli.help.guard.diff": "Muestra detalles breves de los cambios detectados",
        "cli.help.guard.graph": "Muestra el grafo de dependencias PARG de Guardian",
        "cli.help.guard.audit": "Muestra el historial de auditoría local de Guardian",
        "cli.help.guard.verify.runValidation": "Ejecuta los comandos de validación de confianza registrados durante init",
        "cli.help.guard.audit.limit": "Máximo de registros de auditoría que se mostrarán",
        "cli.help.guard.snapshot": "Crea una instantánea de Guardian",
        "cli.help.guard.snapshot.name": "Etiqueta opcional para la instantánea",
        "cli.help.guard.quarantine": "Copia archivos sospechosos en la cuarentena local",
        "cli.help.guard.quarantine.paths": "Rutas relativas opcionales para poner en cuarentena",
        "cli.help.guard.quarantine.reason": "Motivo de la cuarentena",
        "cli.help.guard.rollback": "Restaura la última instantánea conocida como buena",
        "cli.help.guard.rollback.snapshotId": "Identificador de la instantánea que se restaurará",
        "cli.help.guard.rollback.dryRun": "Previsualiza la reversión (opción predeterminada)",
        "cli.help.guard.rollback.apply": "Aplica el plan de reversión aprobado",
        "cli.help.guard.rollback.approve": "Aprueba esta reversión",
        "cli.help.guard.heal": "Recomienda o aplica la recuperación de Guardian",
        "cli.help.guard.heal.apply": "Pone en cuarentena el estado sospechoso y restaura la última instantánea conocida como buena",
        "cli.help.guard.heal.approve": "Aprueba esta reparación",
        "cli.help.guard.repair": "Nombre de compatibilidad para la recuperación de Guardian",
        "cli.help.guard.repair.apply": "Aplica el plan de reparación aprobado",
        "cli.help.guard.repair.approve": "Aprueba esta reparación",
        "cli.help.guard.report": "Imprime un informe de Guardian",
        "cli.help.guard.report.json": "Imprime el informe en JSON",
        "cli.help.guard.proof": "Verifica, atestigua y revisa recibos de Proof Mode",
        "cli.help.guard.proof.operations": "Operaciones de Proof Mode",
        "cli.help.guard.proof.verify": "Verifica un recibo de Proof Mode vinculado a Guardian",
        "cli.help.guard.proof.attest": "Registra un recibo de Proof Mode vinculado a Guardian que se verificó correctamente",
        "cli.help.guard.proof.receipt": "Ruta a un recibo de Proof Mode",
        "cli.help.guard.proof.review": "Ejecuta un análisis consultivo gobernado sobre hechos de Proof verificados",
        "cli.help.guard.proof.provider": "Identificador del proveedor gobernado, como ollama o deterministic",
        "cli.help.guard.proof.model": "Identificador opcional de un modelo registrado",
        "cli.help.guard.proof.allowNetwork": "Permite explícitamente un proveedor remoto configurado; Ollama local no lo requiere",
        "cli.help.guard.proof.history": "Muestra las atestaciones de Proof Mode",
        "cli.help.guard.proof.limit": "Máximo de atestaciones que se mostrarán",
        "cli.help.probe.target": "Objetivo de la prueba (stdlib, accessibility o guardian)",
        "cli.help.probe.category": "Filtrar la salida de stdlib por categoría del manifiesto",
        "cli.help.probe.stability": "Filtrar la salida de stdlib por grupo de estabilidad",
        "cli.help.probe.profile": "Filtrar la salida de accesibilidad por perfil",
        "cli.help.probe.text": "Texto opcional en línea para analizar",
        "cli.probe.stdlibFailure": (
            "[ERROR] La prueba de la biblioteca estándar falló de forma segura."
        ),
        "cli.probe.accessibilityFailure": (
            "[ERROR] La prueba de accesibilidad falló de forma segura."
        ),
        "cli.probe.guardianFailure": (
            "[ERROR] La prueba de Guardian falló de forma segura."
        ),
        "cli.probe.policyFailure": (
            "[ERROR] La prueba de política falló de forma segura."
        ),
        "cli.help.command.build-info": (
            "Muestra el estado de indicadores de funciones y subsistemas"
        ),
        "cli.help.command.perf-log": "Emite un evento de rendimiento (requiere SONA_PERF_LOGS=1)",
        "cli.help.proof.description": (
            "Genera un recibo con Native Core y evidencia de ejecución que protege "
            "la privacidad, o verifica e inspecciona un recibo existente. "
            "La generación nunca cambia a Python."
        ),
        "cli.help.proof.generation": "Generación:",
        "cli.help.proof.allowFsRead": "Permite las lecturas del sistema de archivos",
        "cli.help.proof.allowFsWrite": "Permite las escrituras del sistema de archivos",
        "cli.help.proof.allowNetwork": "Permite la red según la política",
        "cli.help.proof.guardianRoot": "Vincula el proyecto Guardian inicializado",
        "cli.help.proof.summary": "Muestra un resumen legible del resultado",
        "cli.help.proof.limitations": (
            "Los recibos nunca se sobrescriben. El hash propio de schema-1 comprueba "
            "la integridad y coherencia; no autentica al autor, al host de ejecución "
            "ni al firmante."
        ),
        "cli.help.proof.diff": "Compara dos recibos verificados sin ejecutar un programa",
        "multiverse.help": "SIMULATED: compara tres mundos virtuales con un motor Native local",
        "multiverse.source": "Archivo fuente .sona local",
        "multiverse.scenario": "Escenario integrado: save-game",
        "multiverse.scope": "Solo archivos virtuales. No es una prueba de ejecución.",
        "multiverse.summary": "{profile}  |  {status}  |  escritura: {grant}  |  stdout: {size} B",
        "multiverse.completed": "completado",
        "multiverse.write_denied": "escritura denegada",
        "multiverse.storage_full": "falló la escritura (sin espacio)",
        "multiverse.program_error": "error del programa",
        "multiverse.granted": "permitida",
        "multiverse.denied": "denegada",
        "multiverse.same": "Ningún evento difiere de normal.",
        "multiverse.first": "Primera diferencia en el evento {index}: {before} → {after}",
        "multiverse.end": "fin de la traza",
        "multiverse.runner_unavailable": "Selecciona una instalación Native compatible con su simulador mediante SONA_NATIVE_BINARY.",
        "multiverse.invalid_source": "Comprueba si el archivo .sona local cambió o tiene errores de sintaxis o lectura.",
        "multiverse.invalid_scenario": "Usa --scenario save-game.",
        "multiverse.unsupported": "La simulación no admite esta operación o importación.",
        "multiverse.limit_exceeded": "Se superó un límite de simulación. Prueba con un programa más pequeño.",
        "multiverse.cancelled": "Simulación cancelada.",
        "multiverse.internal_error": "Falló la simulación. No hay comparación disponible.",
        "cli.help.proof.diffExit": "Devuelve 3 si cambió el comportamiento registrado",
        "proof.diff.error": "PROOF-DIFF-001: La comparación falló; no se generó ningún resultado.",
        "proof.diff.invalid": "Se rechazó el recibo {side}: {id} [{code}]",
        "proof.diff.title": "Sona Proof Diff · Comparación",
        "proof.diff.before": "Antes",
        "proof.diff.after": "Después",
        "proof.diff.streams": "Cambió la salida: {streams}",
        "proof.diff.sameOutput": "Los resúmenes y tamaños de stdout y stderr coinciden.",
        "proof.diff.grants": "Cambios de permisos",
        "proof.diff.off": "denegado",
        "proof.diff.on": "concedido",
        "proof.diff.first": "Primer efecto diferente: {index}",
        "proof.diff.order": "Solo cambió el orden de los efectos.",
        "proof.diff.unknown": "Cambiaron las operaciones sin clasificar; se omiten sus etiquetas.",
        "proof.diff.context": "Cambió el contexto: {fields}",
        "proof.diff.changed": "Cambió el comportamiento registrado.",
        "proof.diff.same": "No hay cambios en las observaciones comparadas.",
        "proof.diff.limits": "Solo efectos registrados. No se pueden comparar los destinos. No se comprobó la confianza de Guardian.",
        "proof.diff.coverage": "Cobertura limitada: {flags}",
        "cli.help.proof.verify": (
            "Validar la estructura del recibo, los bytes canónicos y el hash propio"
        ),
        "cli.help.proof.inspect": (
            "Verifica primero y muestra los datos registrados del entorno de ejecución "
            "y los efectos"
        ),
        "cli.help.proof.receiptArg": "Ruta a un recibo de Proof Mode",
        "cli.help.proof.jsonArg": "Imprimir JSON legible por máquina",
        "cli.help.guardian.description": (
            "Guardian gestiona la política local de capacidades y una base de confianza "
            "revisada. Empieza con init y luego usa check y explain antes de ejecutar "
            "un flujo de Proof Mode vinculado a Guardian."
        ),
        "cli.help.guardian.formatArg": (
            "Formato de salida; auto usa texto en una terminal y JSON al redirigir"
        ),
        "cli.help.guardian.beginner": "Ruta para principiantes:",
        "cli.help.guardian.readOnly": (
            "check y explain son de solo lectura. Los comandos que cambian el estado "
            "del proyecto requieren los controles documentados de aplicación y aprobación."
        ),
        "cli.help.guardian.init": (
            "Crea la política, la base de confianza, la instantánea y el registro local"
        ),
        "cli.help.guardian.status": "Muestra el estado de inicialización y del disyuntor",
        "cli.help.guardian.verify": "Compara el proyecto actual con la base de confianza",
        "cli.help.guardian.check": (
            "Comprobación de solo lectura de política, base, deriva y Proof Mode"
        ),
        "cli.help.guardian.explain": (
            "Explica las decisiones de capacidad, advertencias y la siguiente acción segura"
        ),
        "cli.help.guardian.diff": (
            "Muestra las diferencias resumidas respecto a la base de confianza"
        ),
        "cli.help.guardian.doctor": "Diagnostica la configuración y preparación de Guardian",
        "cli.help.guardian.graph": "Crea el grafo de relaciones del proyecto",
        "cli.help.guardian.audit": "Lee los registros recientes de auditoría de Guardian",
        "cli.help.guardian.heal": (
            "Previsualiza o aplica la recuperación gobernada de la cuarentena"
        ),
        "cli.help.guardian.repair": "Nombre compatible para el flujo gobernado de recuperación",
        "cli.help.guardian.rollback": "Previsualiza o restaura una instantánea de confianza",
        "cli.help.guardian.history": "Lee el historial reciente de auditoría de Guardian",
        "cli.help.guardian.snapshot": "Crea una instantánea nueva del proyecto",
        "cli.help.guardian.quarantine": "Copia archivos sospechosos en la cuarentena local",
        "cli.help.guardian.report": "Muestra un informe del proyecto Guardian",
        "cli.help.guardian.proof": "Verifica, atestigua y revisa recibos de Proof Mode",
        "cli.help.guardian.proof.verify": (
            "Verifica un recibo de Proof Mode vinculado a Guardian"
        ),
        "cli.help.guardian.proof.attest": (
            "Registra un recibo de Proof Mode exitoso vinculado a Guardian"
        ),
        "cli.help.guardian.proof.review": (
            "Ejecuta análisis consultivo gobernado sobre hechos de Proof verificados"
        ),
        "cli.help.guardian.proof.history": "Muestra el historial de Proof Mode de Guardian",
        "cli.help.guardian.proof.projectRootArg": "Raíz del proyecto Guardian",
        "cli.help.guardian.proof.receiptArg": "Ruta a un recibo de Proof Mode",
        "cli.help.guardian.proof.providerArg": "Identificador del proveedor gobernado",
        "cli.help.guardian.proof.modelArg": "Identificador opcional de un modelo registrado",
        "cli.help.guardian.proof.allowNetworkArg": (
            "Permite explícitamente un proveedor remoto configurado; Ollama local no lo requiere"
        ),
        "cli.help.guardian.proof.limitArg": "Número máximo de atestaciones que se mostrarán",
        "cli.help.aiModel.description": (
            "Gestiona modelos locales de Ollama para IA sin conexión"
        ),
        "cli.help.aiMode.action": (
            "Consulta, activa o desactiva las ayudas de caché/cortacircuitos"
        ),
        "cli.help.aiMode.model": "Modelo que se comprobará al activar (predeterminado: {model})",
        "cli.help.aiMode.persist": (
            "Guardar la preferencia de caché/cortacircuitos en ~/.sona/ai-mode.json"
        ),
        "cli.help.aiModel.operations": "Operaciones de modelos de IA",
        "cli.help.aiModel.status": "Comprueba si el modelo requerido está instalado",
        "cli.help.aiModel.pull": "Descarga el modelo requerido mediante Ollama",
        "cli.help.aiModel.inspectArg": (
            "Nombre del modelo que se inspeccionará "
            "(predeterminado: {model})"
        ),
        "cli.help.aiModel.downloadArg": (
            "Nombre del modelo que se descargará (predeterminado: {model})"
        ),
        "cli.help.model.description": (
            "Gestiona modelos GGUF locales y descriptores de proveedores de IA"
        ),
        "cli.help.model.list": "Lista modelos GGUF locales y descriptores de proveedores",
        "cli.help.model.add": "Registra un artefacto de modelo GGUF local",
        "cli.help.model.inspect": "Inspecciona metadatos y preparación local sin cargar el modelo",
        "cli.help.model.remove": "Quita un modelo del registro sin eliminar su archivo",
        "cli.help.model.default": "Selecciona el modelo GGUF local predeterminado",
        "cli.help.model.register": "Registra un manifiesto de modelo schema-1",
        "cli.help.model.test": "Valida la configuración del modelo",
        "cli.help.model.health": "Muestra el estado del registro de modelos",
        "cli.help.model.pathArg": "Ruta a un archivo de modelo GGUF existente",
        "cli.help.model.idArg": "Identificador estable del modelo",
        "cli.help.model.addId": (
            "Identificador estable del modelo (por defecto, nombre de archivo normalizado)"
        ),
        "cli.help.model.contextArg": (
            "Límite declarado de tokens de contexto (predeterminado: 4096)"
        ),
        "cli.help.model.setDefaultArg": (
            "Selecciona este modelo como predeterminado tras registrarlo"
        ),
        "cli.help.model.verifyHashArg": "Calcula el hash del archivo durante la inspección",
        "cli.help.model.deviceArg": "Selección del dispositivo (auto, cpu o cuda)",
        "cli.help.model.architectureArg": "Etiqueta de arquitectura del modelo",
        "cli.help.model.quantizationArg": "Etiqueta de cuantización del modelo",
        "cli.help.model.manifestArg": "Ruta al manifiesto schema-1 del modelo",
        "cli.help.model.scopeArg": "Ámbito del registro (workspace o user)",
        "cli.model.list.empty": "No hay modelos GGUF locales registrados.",
        "cli.model.list.default": " (predeterminado)",
        "cli.model.list.providers": "Descriptores de proveedor de IA registrados: {count}.",
        "cli.model.inspect.title": "Inspección del modelo Sona",
        "cli.model.inspect.model": "Modelo: {value}",
        "cli.model.inspect.name": "Nombre: {value}",
        "cli.model.inspect.format": "Formato: GGUF v{version}",
        "cli.model.inspect.size": "Tamaño: {value}",
        "cli.model.inspect.architecture": "Arquitectura: {value}",
        "cli.model.inspect.quantization": "Cuantización: {value}",
        "cli.model.inspect.contextDeclared": (
            "Contexto: {configured} tokens configurados; {declared} tokens declarados"
        ),
        "cli.model.inspect.contextUnknown": (
            "Contexto: {configured} tokens configurados; límite del modelo desconocido"
        ),
        "cli.model.inspect.runtime": "Entorno de ejecución: {value}",
        "cli.model.inspect.device": "Dispositivo: {value} (efectivo: {effective})",
        "cli.model.inspect.gpuOffload": "Aceleración GPU: {value}",
        "cli.model.inspect.cpu": "CPU: {model} ({count} núcleos lógicos)",
        "cli.model.inspect.ram": "RAM física: {value}",
        "cli.model.inspect.accelerator": "Acelerador: {value}",
        "cli.model.inspect.integrity": "Integridad: {value}",
        "cli.model.inspect.preflight": "Revisión previa: {value}",
        "cli.model.inspect.note": (
            "Nota: La revisión previa solo comprueba los metadatos del archivo y las "
            "opciones de dispositivo declaradas; no demuestra que el modelo se cargue, "
            "que haya memoria disponible, que la arquitectura sea compatible ni el rendimiento."
        ),
        "cli.model.value.unknown": "desconocido",
        "cli.model.runtime.version": "llama.cpp {version}",
        "cli.model.runtime.unavailable": "llama.cpp no está disponible",
        "cli.model.gpuOffload.available": "disponible en la compilación",
        "cli.model.gpuOffload.notCompiled": "no compilado",
        "cli.model.accelerator.notDetected": "no detectado",
        "cli.model.integrity.verified": "VERIFICADO",
        "cli.model.integrity.mismatch": "NO COINCIDE",
        "cli.model.integrity.notRecomputed": "REGISTRADO, NO RECALCULADO",
        "cli.model.integrity.noHash": "SIN HASH REGISTRADO",
        "cli.model.preflight.passed": "REVISIÓN PREVIA SUPERADA",
        "cli.model.preflight.runtimeUnavailable": "ENTORNO DE EJECUCIÓN NO DISPONIBLE",
        "cli.model.preflight.blocked": "BLOQUEADO",
        "cli.model.preflight.blockerItem": "  - {detail}",
        "cli.model.preflight.warningItem": "  ! {detail}",
        "cli.model.preflight.metadataUnavailable": "No hay metadatos GGUF válidos.",
        "cli.model.preflight.noTensors": "El artefacto GGUF no contiene tensores del modelo.",
        "cli.model.preflight.architectureMismatch": (
            "La arquitectura registrada no coincide con los metadatos GGUF."
        ),
        "cli.model.preflight.contextExceeded": (
            "El contexto configurado supera el límite de contexto declarado por la arquitectura GGUF."
        ),
        "cli.model.preflight.cudaUnavailable": (
            "Se seleccionó CUDA, pero esta compilación de llama.cpp no admite descarga de GPU."
        ),
        "cli.model.preflight.nvidiaUnavailable": (
            "Se seleccionó CUDA, pero no se detectó una GPU NVIDIA."
        ),
        "cli.model.preflight.ramWarning": (
            "El artefacto supera la RAM física observada; podría producirse paginación o fallar la carga."
        ),
        "cli.model.preflight.vramWarning": (
            "El artefacto supera la VRAM de la primera GPU detectada; quizá no quepa una descarga completa."
        ),
        "cli.usage.error": "SonaUsageError: {detail}",
        "cli.usage.invalidChoice": (
            "argumento {argument}: opción no válida {value} (elige entre {choices})"
        ),
        "cli.usage.requiredArguments": (
            "Faltan argumentos obligatorios: {arguments}"
        ),
        "cli.usage.unrecognizedArguments": "argumentos no reconocidos: {arguments}",
        "spm.error.prefix": "error",
        "spm.error.genericFailure": "No se pudo completar el comando de paquetes de forma segura.",
        "spm.error.stateFileMissing": "Falta el archivo de estado del paquete o no es un archivo normal.",
        "spm.error.catalogManifestUnavailable": (
            "No está disponible el MANIFEST.json de la biblioteca estándar."
        ),
        "spm.error.catalogManifestUnreadable": (
            "No se pudo leer de forma segura el MANIFEST.json de la biblioteca estándar."
        ),
        "spm.error.catalogOutputWriteFailed": "No se pudo escribir el catálogo.",
        "spm.error.manifestSchema": "El manifiesto debe declarar spm.schema {schema}.",
        "spm.error.manifestObjectField": "El campo del manifiesto '{field}' debe ser un objeto.",
        "spm.error.manifestDependencyName": (
            "Los nombres de dependencia deben ser identificadores Sona separados por puntos."
        ),
        "spm.error.manifestDependencyRecord": (
            "La dependencia '{name}' debe usar un registro de ruta local."
        ),
        "spm.error.manifestDependencyPath": (
            "La dependencia '{name}' requiere una ruta local no vacía."
        ),
        "spm.error.manifestDependencyVersion": (
            "La dependencia '{name}' tiene un valor de versión no válido."
        ),
        "spm.error.manifestDependencyIntegrity": (
            "La dependencia '{name}' tiene un valor de integridad no válido."
        ),
        "spm.error.manifestDuplicateDependency": (
            "La dependencia '{name}' está declarada más de una vez."
        ),
        "spm.error.manifestAlreadyDeclared": (
            "La dependencia '{name}' ya está declarada en {group}."
        ),
        "spm.error.stateFileInvalidJson": "El archivo {label} no es JSON UTF-8 válido.",
        "spm.error.stateFileNotObject": "El archivo {label} debe contener un objeto JSON.",
        "spm.error.declaredIntegrityMismatch": (
            "La dependencia '{name}' no coincide con la integridad declarada."
        ),
        "spm.error.stagedIntegrityMismatch": (
            "La dependencia '{name}' no superó la verificación provisional."
        ),
        "spm.error.lockSchemaUnsupported": "El esquema del archivo de bloqueo no es compatible.",
        "spm.error.lockAlgorithmUnsupported": (
            "El algoritmo de integridad del archivo de bloqueo no es compatible."
        ),
        "spm.error.lockPackagesNotObject": (
            "El campo packages del archivo de bloqueo debe ser un objeto."
        ),
        "spm.error.lockIncludeDevInvalid": (
            "El valor includeDev del bloqueo schema-2 no es válido."
        ),
        "spm.error.lockEntryNotObject": "La entrada de bloqueo '{name}' debe ser un objeto.",
        "spm.error.lockEntryIncomplete": "La entrada de bloqueo '{name}' está incompleta.",
        "spm.error.lockEntryIntegrityInvalid": (
            "La entrada de bloqueo '{name}' tiene una integridad no válida."
        ),
        "spm.error.lockEntrySourceMetadataInvalid": (
            "La entrada de bloqueo '{name}' tiene metadatos de origen no válidos."
        ),
        "spm.error.projectRootInvalid": "La raíz del proyecto debe ser un directorio existente.",
        "spm.error.modulesDirectoryInvalid": (
            "spm.modulesDir debe ser una ruta relativa segura dentro del proyecto y no solaparse con sus metadatos."
        ),
        "spm.error.pathBoundaryViolation": (
            "Una ruta sale de los límites permitidos del proyecto o de los paquetes."
        ),
        "spm.error.symlinkPathForbidden": (
            "SPM no permite rutas que atraviesen enlaces simbólicos."
        ),
        "spm.error.dependencySourceUnavailable": (
            "El origen de la dependencia local no está disponible o no se puede inspeccionar de forma segura."
        ),
        "spm.error.dependencySourceOverlap": (
            "El origen de la dependencia no puede solaparse con el proyecto ni con el destino de instalación."
        ),
        "spm.error.dependencyTreeEntryUnsupported": (
            "El árbol de dependencias contiene una entrada que no es un archivo ni un directorio normal."
        ),
        "spm.error.installStagingFailed": (
            "Falló la preparación de la instalación; no se modificó el estado activo."
        ),
        "spm.error.installCommitRolledBack": (
            "Falló la confirmación de la instalación; se restauró el estado anterior."
        ),
        "spm.error.installRecoveryIncomplete": (
            "Falló la confirmación y la recuperación automática está incompleta."
        ),
        "spm.error.metadataWriteFailed": (
            "No se pudieron guardar los metadatos del paquete de forma atómica."
        ),
        "spm.error.installTargetsOverlap": (
            "Las dependencias '{left}' y '{right}' tienen destinos de instalación "
            "superpuestos."
        ),
        "spm.init.completed": "Manifiesto inicializado: {path}",
        "spm.list.empty": "No hay dependencias",
        "spm.add.kind.dependency": "dependencia",
        "spm.add.kind.devDependency": "dependencia de desarrollo",
        "spm.add.completed": "Se agregó {kind} '{name}' -> {path}",
        "spm.install.item": "Instalado: {name}",
        "spm.install.modulesDir": "Directorio de módulos: {path}",
        "spm.lock.summary": "Archivo de bloqueo: schema-{schema} ({algorithm})",
        "spm.list.item": "{name} -> {path}",
        "spm.lock.completed": (
            "Se bloquearon {count} paquete(s) en {filename} con {algorithm}"
        ),
        "spm.verify.count": "Verificados: {count} correctos",
        "spm.verify.missingHeading": "Faltan ({count}):",
        "spm.verify.integrityHeading": "Errores de integridad ({count}):",
        "spm.verify.integrityItem": (
            "  - {name}: esperado {expected}..., recibido {actual}..."
        ),
        "spm.verify.manifestHeading": "Diferencias en el manifiesto ({count}):",
        "spm.verify.success": "Todos los paquetes se verificaron correctamente.",
        "spm.catalog.written": "Catálogo escrito en {path}",
        "spm.catalog.title": "stdlib de Sona v{version}",
        "spm.catalog.moduleCount": "Módulos totales: {count}",
        "spm.catalog.categories": "Categorías: {categories}",
        "spm.catalog.modulesHeading": "Módulos:",
        "spm.catalog.moduleItem": "  [{category}] {name}{suffix}",
        "cli.usage.hint": "  sugerencia: usa 'sona --help' para ver los comandos disponibles.",
        "cli.check.fileNotFound": "Archivo no encontrado: {file}",
        "cli.check.notRegularFile": "El destino de comprobación no es un archivo normal: {file}",
        "cli.check.notRegularFileHint": "  sugerencia: pasa una ruta de archivo .sona o .smod.",
        "cli.check.pathHint": "  sugerencia: comprueba la ruta e inténtalo de nuevo.",
        "cli.check.syntaxPassed": "[OK] Comprobación de sintaxis correcta para {file}",
        "cli.check.syntaxFailed": "[ERROR] La comprobación de sintaxis falló para {file}",
        "cli.check.parserUnavailable": (
            "[ERROR] No se pudo cargar el código fuente o el analizador canónico."
        ),
        "cli.check.internalFailure": (
            "[ERROR] Se produjo un error interno al comprobar la sintaxis."
        ),
        "cli.check.warnings": "[WARN] Advertencias:",
        "cli.check.suggestions": "[HINT] Sugerencias:",
        "cli.format.fileNotFound": "[ERROR] Archivo no encontrado: {file}",
        "cli.format.alreadyFormatted": "[OK] Ya tiene formato: {file}",
        "cli.format.formatted": "[OK] Formato aplicado: {file}",
        "cli.format.failed": "[ERROR] Error de formato: {error}",
        "cli.error.detailsWithheld": "Se omitieron los detalles de error por seguridad.",
        "cli.transpile.fileNotFound": "[ERROR] Archivo no encontrado: {file}",
        "cli.transpile.failedHeading": "[ERROR] Error de transpilación:",
        "cli.transpile.warningsHeading": "[WARN] Advertencias de transpilación:",
        "cli.transpile.completed": "[OK] Transpilado {source} a {output}",
        "cli.transpile.failed": "[ERROR] Error de transpilación: {error}",
        "cli.doctor.title": "[DOCTOR] Sona Doctor - Comprobación del sistema",
        "cli.doctor.stdlibRoot": "[OK] Raíz de Stdlib: {path}",
        "cli.doctor.stdlibModules": (
            "[OK] Módulos: {mods} (nativos {native}, anidados {nested}, "
            "de usuario {user})"
        ),
        "cli.doctor.stdlibDiscovery": (
            "[OK] Descubrimiento de Stdlib: metadatos del manifiesto estático"
        ),
        "cli.doctor.stdlibUnavailable": (
            "[WARN] Stdlib: comprobación de estado no disponible; se omitieron los detalles."
        ),
        "cli.doctor.details": "[INFO] Diagnósticos detallados:",
        "cli.doctor.modelReadiness": "[AI] Disponibilidad del modelo sin conexión:",
        "cli.doctor.model": "Modelo {model} disponible en {host}",
        "cli.doctor.status": "Estado: {status}",
        "cli.doctor.hint": "Pista: {detail}",
        "cli.doctor.state.notRunning": "no está en ejecución",
        "cli.doctor.state.missing": "falta el modelo",
        "cli.doctor.state.error": "error",
        "cli.doctor.state.unknown": "desconocido",
        "cli.doctor.localAiDetailsWithheld": (
            "Se omitieron los detalles de diagnóstico de IA local."
        ),
        "cli.doctor.runtimeFeatures": "[AI] Funciones del entorno de ejecución:",
        "cli.doctor.cacheEnabled": "Caché habilitada: {enabled}",
        "cli.doctor.breakerEnabled": "Cortacircuitos habilitado: {enabled}",
        "cli.doctor.enableHint": (
            "Pista: ejecuta 'sona ai-mode enable --persist' para activar ambos "
            "cuando el modelo esté listo."
        ),
        "cli.doctor.disableHint": (
            "Pista: usa 'sona ai-mode disable' para revertirlo cuando sea necesario."
        ),
        "cli.doctor.persistedDefaults": (
            "Valores predeterminados persistidos ({path}): caché={cache}, "
            "cortacircuitos={breaker}"
        ),
        "cli.doctor.persistedDefaultsUnset": (
            "Valores predeterminados persistidos: no establecidos (destino {path})"
        ),
        "cli.aiMode.modelStatus": "[AI] Estado del modelo: {status}",
        "cli.aiMode.status.ready": "listo",
        "cli.aiMode.status.notRunning": "no está en ejecución",
        "cli.aiMode.status.missing": "falta el modelo",
        "cli.aiMode.status.error": "error",
        "cli.aiMode.status.unknown": "desconocido",
        "cli.aiModel.host": "[AI] Servidor de Ollama: {host}",
        "cli.aiModel.ollamaUnavailable": (
            "[WARN] Ollama no está en ejecución. Instálalo o inícialo desde {url}."
        ),
        "cli.aiModel.detail": "       Detalle: {detail}",
        "cli.ollama.detailsWithheld": "Se ocultaron los detalles de diagnóstico de Ollama por seguridad.",
        "cli.aiModel.ready": "[OK] El modelo '{model}' está listo para el modo sin conexión.",
        "cli.aiModel.downloaded": "[OK] El modelo '{model}' se descargó correctamente.",
        "cli.aiModel.error": "[ERROR] Falló la comprobación del modelo: {detail}",
        "cli.aiModel.missing": (
            "[WARN] Falta el modelo '{model}'. Ejecuta '{command}' para descargarlo (~4 GB)."
        ),
        "cli.aiMode.helpersUnavailable": "[ERROR] Utilidades de IA local no disponibles.",
        "cli.aiMode.resolveHint": (
            "      Resuelve el problema anterior y vuelve a ejecutar 'sona ai-mode enable'."
        ),
        "cli.aiMode.modelSkipped": (
            "[AI] Estado del modelo: omitido (disable no requiere comprobar modelos locales)"
        ),
        "cli.aiMode.persistIgnored": "[WARN] --persist se ignora para 'status'.",
        "cli.aiMode.cacheEnabled": "[AI] Caché habilitada: {enabled}",
        "cli.aiMode.breakerEnabled": "[AI] Cortacircuitos habilitado: {enabled}",
        "cli.aiMode.persistedUnset": (
            "[AI] Valores predeterminados persistidos: no configurados "
            "(usa --persist para guardarlos)."
        ),
        "cli.aiMode.targetFile": "      Archivo de destino: {path}",
        "cli.aiMode.persisted": (
            "[AI] Valores predeterminados persistidos ({path}): caché={cache}, "
            "cortacircuitos={breaker}"
        ),
        "cli.aiMode.sessionCleared": "[AI] Se eliminaron {keys} de este proceso.",
        "cli.aiMode.sessionEmpty": "[AI] No había anulaciones de entorno de sesión activas.",
        "cli.aiMode.storedBothOff": (
            "[OK] Valores predeterminados persistidos en {path} (caché/disyuntor desactivados)."
        ),
        "cli.aiMode.storeFailed": (
            "[WARN] No se pudieron guardar los valores predeterminados de IA local; "
            "se omitieron los detalles."
        ),
        "cli.aiMode.disablePersistenceFailed": (
            "[WARN] Se eliminaron las anulaciones de sesión; no se cambiaron "
            "los valores predeterminados persistidos."
        ),
        "cli.aiMode.removed": "[OK] Valores predeterminados persistidos eliminados: {path}.",
        "cli.aiMode.noPersisted": "[AI] No había valores predeterminados persistidos.",
        "cli.aiMode.removeWindows": "[HINT] Elimina estas variables de tu shell actual:",
        "cli.aiMode.removePosix": "[HINT] Elimina las variables de entorno con:",
        "cli.aiMode.reverted": (
            "[OK] Se revirtieron los valores predeterminados del modo de IA local. "
            "Reinicia tu shell/editor si es necesario."
        ),
        "cli.aiMode.enableWindows": (
            "[HINT] Ejecuta estos comandos en PowerShell para habilitar permanentemente "
            "la caché y el cortacircuitos:"
        ),
        "cli.aiMode.enablePosix": (
            "[HINT] Ejecuta estos comandos en tu shell para habilitar la caché "
            "y el cortacircuitos:"
        ),
        "cli.aiMode.stored": "[OK] Valores predeterminados persistidos en {path}.",
        "cli.aiMode.verified": (
            "[OK] Dependencias del modo de IA local verificadas. "
            "Reinicia tu shell/editor si es necesario."
        ),
        "cli.doctor.sessionOverrides": "Anulaciones de sesión:",
        "cli.doctor.unset": "sin configurar",
        "cli.doctor.on": "activado",
        "cli.doctor.off": "desactivado",
        "guardian.state": "Estado",
        "guardian.baseline": "Base de confianza",
        "guardian.proofMode": "Modo Proof",
        "guardian.policy": "Política",
        "guardian.capabilities": "Capacidades",
        "guardian.warnings": "Advertencias",
        "guardian.next": "Siguiente",
        "proof.titleVerification": "Verificación de Proof Mode",
        "proof.titleInspection": "Inspección de Proof Mode",
        "proof.receipt": "Recibo",
        "proof.integrity": "Integridad",
        "proof.execution": "Ejecución",
        "proof.program": "Programa",
        "proof.runtime": "Entorno de ejecución",
        "proof.engine": "Motor",
        "proof.pythonInvolved": "involucrado",
        "proof.pythonNotInvolved": "no intervino en la ejecución registrada",
        "proof.fallback": "Alternativa",
        "proof.guardian": "Guardian",
        "proof.schema": "Esquema",
        "proof.runtimeIdentity": "Identidad del entorno de ejecución",
        "proof.nativeBinary": "binario nativo",
        "proof.sourceRevision": "revisión del código fuente",
        "proof.nativeNotRecorded": "binario nativo no registrado por este productor",
        "proof.revisionNotRecorded": "revisión del código fuente no registrada por este productor",
        "proof.diagnostic": "Diagnóstico",
        "proof.message": "Mensaje",
        "proof.capabilities": "Capacidades",
        "proof.observedEffects": "Efectos observados",
        "proof.none": "ninguno",
        "proof.programIdentity": "Identidad del programa",
        "proof.source": "fuente",
        "proof.container": "contenedor",
        "proof.outputIdentity": "Identidad de salida",
        "proof.stdout": "salida estándar",
        "proof.stderr": "salida de error",
        "proof.receiptIdentity": "Identidad del recibo",
        "proof.generated": "generado",
        "proof.hash": "hash",
        "proof.sourceBackedBytecode": "bytecode respaldado por el código fuente",
    },
    "ja": {
        "cli.help.description": "Sona v{version}: 実行証拠を任意で付けられるシンプルなプログラム",
        "runtime.diagnostic.undefinedName": "未定義の名前 '{name}' です。",
        "runtime.diagnostic.undefinedNameHint": "使用する前に名前を宣言してください。",
        "runtime.diagnostic.notCallable": "型 '{type_name}' のオブジェクトは呼び出せません。",
        "runtime.diagnostic.notCallableHint": (
            "関数の値を呼び出すか、呼び出しの括弧を削除してください。"
        ),
        "runtime.unexpectedFailure": "予期しない実行時エラーが発生しました。詳細は省略しました。",
        "parser.diagnostic.unsupportedFnKeyword": "'fn' キーワードは Sona ではサポートされていません。",
        "parser.diagnostic.unsupportedFnKeywordHint": "'func' を使って関数を宣言してください。",
        "setup.azure.cliFailure": "Azure CLI の呼び出しに失敗しました: {detail}",
        "setup.azure.parseFailure": "Azure CLI の JSON を解析できませんでした: {detail}",
        "setup.azure.loginStarting": "[INFO] Azure にログインしています。",
        "setup.azure.loginFailed": (
            "Azure へのログインに失敗しました。'az login' を実行して、もう一度お試しください。"
        ),
        "setup.azure.noAccount": "{label}が Azure に見つかりません。",
        "setup.azure.accountLabel": "Azure OpenAI アカウント",
        "setup.azure.selectAccount": "{label}を選択してください：",
        "setup.azure.chooseNumber": "1～{count} の番号を入力してください：",
        "setup.azure.invalidSelection": "選択が無効です。もう一度お試しください。",
        "setup.azure.keysFailed": "選択したアカウントのキーを取得できませんでした。",
        "setup.azure.manualTitle": "[INFO] Azure OpenAI を手動で設定",
        "setup.azure.manualIntro": (
            "Azure OpenAI のエンドポイント、API キー、デプロイ名が必要です。"
        ),
        "setup.azure.endpointPrompt": "Azure OpenAI エンドポイント: ",
        "setup.azure.endpointRequired": "[ERROR] エンドポイントを入力してください。",
        "setup.azure.apiKeyPrompt": "API キー: ",
        "setup.azure.apiKeyRequired": "[ERROR] API キーを入力してください。",
        "setup.azure.deploymentPrompt": "デプロイ名 [{deployment}]: ",
        "setup.plannedConfiguration": "予定している設定:",
        "setup.azure.endpointLabel": "  エンドポイント: {endpoint}",
        "setup.azure.deploymentLabel": "  デプロイ: {deployment}",
        "setup.dryRun": "[INFO] ドライラン: ファイルには書き込みません。",
        "setup.configWritten": "[OK] ユーザー設定を保存しました: {path}",
        "setup.configUnsafe": (
            "[ERROR] リンク先または通常ファイルではないユーザー設定ファイルは置き換えません。"
        ),
        "setup.envUpdated": "[OK] ワークスペースの .env を更新しました: {path}",
        "setup.envUnsafe": (
            "[ERROR] リンク先または通常ファイルではないワークスペースの .env は更新しません。"
        ),
        "setup.azure.keyNotPersisted": (
            "[INFO] API キーは保存されていません。プロセス環境を使うか、"
            "--write-env-secret を指定して再実行してください。"
        ),
        "setup.azure.manualComplete": "[OK] Azure の手動設定が完了しました。",
        "setup.local.manualTitle": "[INFO] ローカル AI を手動で設定",
        "setup.local.manualIntro": "ダウンロード済みの Ollama モデルを使用します。",
        "setup.local.modelPrompt": "Ollama モデル [{model}]: ",
        "setup.local.ollamaUnavailable": "[ERROR] Ollama が起動していないか、接続できません。",
        "setup.local.runtimeDetail": "        詳細: {detail}",
        "setup.local.startOllama": "        Ollama を起動して再実行してください: sona setup manual",
        "setup.local.modelMissing": (
            "[ERROR] モデル '{model}' は Ollama にインストールされていません。"
        ),
        "setup.local.modelPullSona": (
            "        次のコマンドでダウンロードできます: sona ai-model pull --model {model}"
        ),
        "setup.local.modelPullOllama": "        または実行: ollama pull {model}",
        "setup.local.providerLabel": "  プロバイダー: Ollama",
        "setup.local.hostLabel": "  ホスト: {host}",
        "setup.local.modelLabel": "  モデル: {model}",
        "setup.local.manualComplete": "[OK] ローカル AI の手動設定が完了しました。",
        "setup.manualTitle": "[INFO] Sona AI の手動設定",
        "setup.providerPrompt": "プロバイダー [azure/local]（Enter で Azure）: ",
        "setup.azure.cliMissing": (
            "[ERROR] Azure CLI が見つかりません。https://aka.ms/azcli から"
            "インストールしてください。"
        ),
        "setup.azure.useManual": "        または実行: sona setup manual",
        "setup.azure.cliNotWorking": "[ERROR] Azure CLI が見つからないか、正常に動作していません。",
        "setup.azure.installOrManual": (
            "        https://aka.ms/azcli からインストールするか、"
            "sona setup manual を実行してください"
        ),
        "setup.error": "[ERROR] {detail}",
        "setup.azure.failureDetailsWithheld": (
            "[ERROR] Azure のセットアップに失敗しました。例外の詳細は省略しました。"
        ),
        "setup.azure.accountIncomplete": (
            "[ERROR] 選択したアカウントに名前またはリソースグループがありません。"
        ),
        "setup.azure.endpointMissing": (
            "[ERROR] 選択したアカウントに表示可能なエンドポイントがありません。"
        ),
        "setup.azure.apiKeyMissing": "[ERROR] API キーを取得できませんでした。",
        "setup.azure.complete": "[OK] Azure の設定が完了しました。",
        "cli.help.setup.targets": "セットアップ対象",
        "cli.setup.targetMissing": "[ERROR] セットアップ先がないか不明です。次をお試しください:",
        "cli.setup.azureExample": "   sona setup azure  (Azure CLI を使用)",
        "cli.setup.manualExample": "   sona setup manual  (手動入力)",
        "cli.setup.loadFailure": (
            "[ERROR] Sona setup を利用できません。インストールを確認して、もう一度お試しください。"
        ),
        "cli.help.setup.azure": "Sona 用に Azure OpenAI を設定",
        "cli.help.setup.manual": "Azure OpenAI の手動設定（Azure CLI 不要）",
        "cli.help.setup.dryRun": "ファイルを書き込みません",
        "cli.help.setup.workspace": ".env を更新するワークスペースディレクトリ",
        "cli.help.setup.manualMode": "Azure CLI を使わずに手動設定",
        "cli.help.setup.writeEnvSecret": (
            "プロバイダーキーをワークスペースの .env に書き込むことを明示的に許可"
        ),
        "cli.help.epilog": (
            "通常の実行から始めます（Proof Mode のレシートは作成されません）：\n"
            "  sona run hello.sona\n"
            "  sona hello.sona\n\n"
            "Native 実行証拠を作成して検証します：\n"
            "  sona proof hello.sona --receipt hello.sproof --engine native\n"
            "  sona proof verify hello.sproof\n"
            "  sona proof inspect hello.sproof\n\n"
            "プロジェクトローカルのポリシーと信頼済みベースラインを追加します：\n"
            "  sona guardian init --project-root .\n"
            "  sona guardian check --project-root .\n"
            "  sona guardian explain --project-root .\n\n"
            "ガイド: https://github.com/Bryantad/Sona/tree/main/docs/getting-started"
        ),
        "cli.help.locale": "ユーザー向けメッセージの言語を選択します（en, es, ja, zh-CN）",
        "cli.help.usage": "使い方: ",
        "cli.help.typesStatus": "有効な型チェック設定を表示して終了します",
        "cli.help.commands": "使用可能なコマンド",
        "cli.help.positionalArguments": "位置引数",
        "cli.help.optionalArguments": "オプション",
        "cli.help.showHelp": "ヘルプを表示して終了",
        "cli.help.showVersion": "プログラムのバージョンを表示して終了",
        "cli.help.command.run": "Proof Mode のレシートを作成せずに Sona ファイルを実行",
        "cli.help.command.check": "Sona の構文を確認",
        "cli.help.command.format": "Sona コードを整形",
        "cli.help.run.file": "実行する Sona ファイル",
        "cli.help.run.json": "実行ストリームと構造化診断を JSON で返す",
        "cli.help.run.safe": "セーフモードを有効にする",
        "cli.help.run.compatibility": (
            "フロントエンド互換モード。auto は従来のフォールバック動作を維持"
        ),
        "cli.help.run.debug": "デバッグ出力を有効にする",
        "cli.run.debug.executing": "[DEBUG] 実行中: {file}",
        "cli.pythonExecution.failure": (
            "Python スクリプトの実行に失敗しました。例外の詳細は省略しました。"
        ),
        "cli.run.debug.safeMode": "セーフモード: {state}",
        "cli.run.debug.enabled": "有効",
        "cli.run.debug.disabled": "無効",
        "cli.run.debug.typeChecking": "型チェック: {mode}",
        "cli.run.debug.executionCompleted": "[OK] 実行完了。結果: {result}",
        "cli.run.receiptWriteFailed": (
            "[WARN] 実行レシートを書き込めませんでした。"
            "プログラムの結果に変更はありません。"
        ),
        "cli.run.summary.title": "[実行サマリー]",
        "cli.run.summary.file": "ファイル: {file}",
        "cli.run.summary.interpreter": "インタープリター: {variant} ({name})",
        "cli.run.summary.safeMode": "セーフモード: {state}",
        "cli.run.summary.duration": "実行時間: {duration}",
        "cli.run.summary.statements": (
            "ステートメント: {statements} (Python ブロック: {python_blocks}, "
            "Python エクスポート: {python_exports})"
        ),
        "cli.run.summary.fallback": "フォールバック: {reason}",
        "cli.run.summary.hint": "ヒント: {hint}",
        "cli.run.summary.types": "型チェック: {mode} (エラー={errors}, 警告={warnings})",
        "cli.run.summary.capabilities": "機能 {entries}",
        "cli.run.summary.lastResult": "最終結果: {result}",
        "cli.help.run.errors": "エラー出力モード（explain|trace|both）",
        "cli.help.run.types": (
            "型チェックモード（off|warn|on）。環境変数 SONA_TYPES より優先"
        ),
        "cli.help.run.typesLog": (
            "型チェックログの詳細度を制御（all|errors|silent）"
        ),
        "cli.help.run.summary": "完了後に構造化実行サマリーを表示",
        "cli.help.run.receipt": "このパスに実行レシート JSON を書き込む",
        "cli.help.run.receiptEnv": "レシートに含める環境変数キー（複数指定可能）",
        "cli.help.check.file": "構文を確認する Sona ファイル",
        "cli.help.check.format": "出力形式（text または json）を選択",
        "cli.help.format.file": "整形する Sona ファイル",
        "cli.help.transpile.file": "トランスパイルする Sona ファイル",
        "cli.help.transpile.output": "出力ファイルのパス",
        "cli.help.transpile.coreOnly": (
            "コア構文のみを出力（認知/AI ヘルパーをスキップ）"
        ),
        "cli.help.profile.summary": "Sona プログラムを実行せずにソース構造を分析",
        "cli.help.profile.file": "静的解析する Sona ファイル",
        "cli.help.profile.aiInsights": "AI による分析を生成",
        "cli.profile.staticStart": "[情報] Sona ソースを分析します（静的解析のみ）: {file}",
        "cli.profile.staticTitle": "[結果] 静的ソースプロファイル",
        "cli.profile.file": "   ファイル: {file}",
        "cli.profile.analysisTime": "   解析時間: {seconds:.6f}秒",
        "cli.profile.notExecuted": "   Sona プログラムは実行されていません。",
        "cli.benchmark.staticStart": "[情報] 静的解析のみを測定します: {file}",
        "cli.benchmark.staticTitle": "[結果] 静的アナライザーベンチマーク（{iterations} 回）:",
        "cli.benchmark.comparisonUnavailable": "過去の比較データがないため、バージョン比較は行いませんでした。",
        "cli.help.benchmark.summary": "静的解析を測定します。Sona プログラムは実行しません",
        "cli.help.benchmark.file": "静的解析の測定対象となる Sona ファイル",
        "cli.help.benchmark.compareVersions": "過去の比較データがないことを表示",
        "cli.help.benchmark.aiRecommendations": (
            "AI パフォーマンスの推奨事項を取得"
        ),
        "cli.help.suggest.file": "分析する Sona ファイル",
        "cli.help.suggest.cognitive": "認知プログラミングの提案に焦点を当てる",
        "cli.help.suggest.performance": "パフォーマンスに関する提案に焦点を当てる",
        "cli.help.suggest.accessibility": "アクセシビリティに関する提案に焦点を当てる",
        "cli.help.suggest.ai": "設定済み AI バックエンドを使用（既定は高速なローカル分析）",
        "cli.help.suggest.format": "出力形式",
        "cli.help.suggest.provider": "使用するプロバイダー ID",
        "cli.help.suggest.model": "使用するモデル ID",
        "cli.help.explain.file": "説明する Sona ファイル",
        "cli.help.explain.style": "説明のスタイル",
        "cli.help.explain.format": "出力形式",
        "cli.help.explain.provider": "使用するプロバイダー ID",
        "cli.help.explain.model": "使用するモデル ID",
        "cli.help.explain.ai": "設定済み AI バックエンドを使用（既定は高速なローカル分析）",
        "cli.help.workflow.description": "作業を再開せずに永続ワークフローの状態を確認",
        "cli.help.workflow.list": "検証済みワークフロースナップショットを一覧表示",
        "cli.workflow.list.empty": "保存されたワークフローはありません。",
        "cli.workflow.inspect.title": "ワークフロー {workflow_id}",
        "cli.workflow.inspect.state": "状態        {state}",
        "cli.workflow.inspect.progress": "進捗        {completed}/{total} ステップ",
        "cli.workflow.inspect.progressValue": "{completed}/{total} ステップ",
        "cli.workflow.inspect.task": "タスク {task_id}  {state}",
        "cli.workflow.inspect.step": "  {operation}  {state}",
        "cli.workflow.error.unknownId": "[ERROR] 不明なワークフロー ID です。",
        "cli.workflow.error.commandRequired": (
            "[ERROR] ワークフローコマンドがありません。list または inspect を指定してください。"
        ),
        "cli.workflow.error.unavailable": (
            "[ERROR] ワークフローを確認できません。"
        ),
        "cli.workflow.error.unavailableHint": (
            "  ヒント: ワークフロージャーナルへのアクセスと整合性を確認してから"
            "再試行してください。"
        ),
        "cli.model.health.available": "利用可能",
        "cli.model.health.unavailable": "利用不可",
        "cli.model.health.disabled": "無効",
        "cli.model.health.configured": "設定済み",
        "cli.model.health.unsupported": "このバージョンではこのプロバイダーを意図的に無効にしています。",
        "cli.model.health.descriptorDisabled": "記述子が無効です。",
        "cli.model.health.deterministicReady": "ローカルの決定論的プロバイダーは準備完了です。",
        "cli.model.health.ollamaReady": "Ollama は実行中で、モデルはインストール済みです。",
        "cli.model.health.ollamaMissing": "Ollama が停止中かモデルが未インストールです。ダウンロードには明示的な操作が必要です。",
        "cli.model.health.pathExists": "設定されたローカルパスが存在します。",
        "cli.model.health.pathMissing": "設定されたローカルパスが存在しません。",
        "cli.model.health.endpointPresent": "エンドポイントは設定済みです。リクエストは送信していません。",
        "cli.model.health.endpointMissing": "必要なエンドポイントが設定されていません。",
        "cli.model.commandFailed": "[ERROR] モデルコマンドを完了できませんでした。",
        "cli.model.commandFailedHint": (
            "  ヒント: モデル入力またはレジストリへのアクセスを確認してから再試行してください。"
        ),
        "cli.govern.commandFailed": "[ERROR] ガバナンスコマンドを完了できませんでした。",
        "cli.govern.commandFailedHint": (
            "  ヒント: ポリシーファイルとワークスペースへのアクセスを確認してから再試行してください。"
        ),
        "cli.enhanced.commandFailed": (
            "[ERROR] コマンドに失敗しました。入力と設定を確認してください。"
            "機密情報は表示されません。"
        ),
        "cli.enhanced.aiOutputUnavailable": (
            "[警告] AI の補助出力を利用できません。機密情報は表示されません。"
        ),
        "cli.enhanced.usage.profile": "使い方: sona profile <file.sona> [--ai-insights]",
        "cli.enhanced.usage.benchmark": "使い方: sona benchmark <file.sona> [--compare-versions] [--ai-recommendations]",
        "cli.enhanced.usage.suggest": "使い方: sona suggest <file.sona> [--cognitive] [--performance] [--accessibility] [--ai]",
        "cli.enhanced.usage.explain": "使い方: sona explain <file.sona> [--style simple|detailed|cognitive] [--ai]",
        "cli.enhanced.fileNotFound": "[ERROR] ファイルが見つかりません: {file}",
        "cli.enhanced.installHint": "        transformers/torch をインストールするか、SONA_AI_BACKEND=ollama を設定して Ollama を起動してください。",
        "cli.enhanced.aiInsightsUnavailable": "[警告] 依存パッケージがないため、AI 分析を利用できません。",
        "cli.enhanced.aiRecommendationsUnavailable": "[警告] 依存パッケージがないため、AI による推奨を利用できません。",
        "cli.enhanced.modeAI": "AI",
        "cli.enhanced.modeLocal": "ローカル",
        "cli.enhanced.suggest.start": "[情報] {mode}で提案を生成します: {file}",
        "cli.enhanced.explain.start": "[情報] コードを説明します（{mode}）: {file}",
        "cli.enhanced.style": "スタイル: {style}",
        "cli.enhanced.profile.analysisHeading": "[分析] コード分析:",
        "cli.enhanced.profile.lines": "   コード行数: {count}",
        "cli.enhanced.profile.functions": "   関数: {count}",
        "cli.enhanced.profile.classes": "   クラス: {count}",
        "cli.enhanced.profile.loops": "   ループ: {count}",
        "cli.enhanced.profile.conditionals": "   条件分岐: {count}",
        "cli.enhanced.profile.cognitiveKeywords": "   認知キーワード: {count}",
        "cli.enhanced.insights.heading": "[AI] 分析:",
        "cli.enhanced.insights.performance": "   パフォーマンス: {suggestion}...",
        "cli.enhanced.insights.goodPatterns": "   [OK] 認知プログラミングパターンを適切に使用しています",
        "cli.enhanced.insights.addKeywords": "   [提案] アクセシビリティ向上のため認知キーワードを追加してください",
        "cli.enhanced.benchmark.average": "   平均時間: {seconds:.4f}秒",
        "cli.enhanced.benchmark.minimum": "   最小時間: {seconds:.4f}秒",
        "cli.enhanced.benchmark.maximum": "   最大時間: {seconds:.4f}秒",
        "cli.enhanced.benchmark.consistency": "   一貫性: {percent:.1f}%",
        "cli.enhanced.recommendations.heading": "[AI] パフォーマンスに関する推奨事項:",
        "cli.enhanced.recommendations.wellOptimized": "   コードは適切に最適化されているようです",
        "cli.enhanced.performance.unavailable": "パフォーマンス分析を利用できません",
        "cli.enhanced.category.cognitive": "認知",
        "cli.enhanced.category.performance": "パフォーマンス",
        "cli.enhanced.category.accessibility": "アクセシビリティ",
        "cli.enhanced.category.other": "その他",
        "cli.enhanced.suggestions.heading": "\n[提案] {category}に関する提案:",
        "cli.enhanced.suggestions.empty": "[情報] 提案は生成されませんでした。",
        "cli.enhanced.static.wrapLongLines": "長い行を折り返すと、狭いエディターパネルでも読みやすくなります。",
        "cli.enhanced.static.descriptiveNames": "複数の単語からなる概念には、区切りを含む説明的な名前を使用してください。",
        "cli.enhanced.static.addComments": "設定、変換、出力の各部分に短いコメントを追加してください。",
        "cli.enhanced.static.noAccessibilityIssues": "静的な構造から明らかなアクセシビリティ上の問題は見つかりませんでした。",
        "cli.enhanced.explanation.intro": "このコードは Sona のプログラミング処理を行います。",
        "cli.enhanced.explanation.definedFunctions": "次の関数を定義しています: {names}。",
        "cli.enhanced.explanation.imports": "主な処理を実行する前に、1 つ以上のモジュールを読み込みます。",
        "cli.enhanced.explanation.prints": "ユーザー向けの出力を表示します。",
        "cli.enhanced.explanation.returns": "計算した値を返す関数が少なくとも 1 つあります。",
        "cli.enhanced.explanation.conditionalLogic": "条件に応じた分岐処理を含みます。",
        "cli.enhanced.explanation.loopLogic": "ループを使って処理を繰り返します。",
        "cli.enhanced.explanation.structure": "コード構造:",
        "cli.enhanced.explanation.lines": "- 内容のある行 {count} 行",
        "cli.enhanced.explanation.functionCount": "- 関数定義 {count} 個",
        "cli.enhanced.explanation.loopCount": "- ループ {count} 個",
        "cli.enhanced.explanation.conditionalCount": "- 条件分岐 {count} 個",
        "cli.enhanced.explanation.commentMarkers": "- コメント記号 {count} 個",
        "cli.enhanced.explanation.cognitiveNotes": "認知に関するメモ:",
        "cli.enhanced.cognitive.breakSections": "確認しやすくするため、ファイルを小さなセクションや補助関数に分割してください。",
        "cli.enhanced.cognitive.groupFunctions": "関連する関数をまとめ、各セクションの目的を明確にしてください。",
        "cli.enhanced.cognitive.addComments": "分かりにくい処理の前後に短いコメントを追加し、認知負荷を軽減してください。",
        "cli.enhanced.cognitive.addNote": "重要なロジックの近くに think/focus の短いメモを追加することを検討してください。",
        "cli.enhanced.cognitive.nameIntermediates": "複雑な分岐やループの前に、中間値へ分かりやすい名前を付けてください。",
        "cli.enhanced.cognitive.none": "優先度の高い認知面の提案は見つかりませんでした。",
        "cli.enhanced.cognitive.analysisHeading": "[認知] 認知分析:",
        "cli.enhanced.cognitive.complexity": "   複雑さ: {value}",
        "cli.enhanced.cognitive.suggestions": "   提案: {items}",
        "cli.enhanced.performance.reviewLoops": "ループ内で繰り返している処理を一度だけ計算できないか確認してください。",
        "cli.enhanced.performance.focusImports": "起動処理を予測しやすくするため、必要なモジュールだけを読み込んでください。",
        "cli.enhanced.performance.profileFirst": "最適化の前に最も遅い処理を計測してください。このファイルはプロファイリングが役立つ規模です。",
        "cli.enhanced.performance.none": "静的構造から明らかなパフォーマンス上の問題は見つかりませんでした。",
        "cli.help.workflow.inspect": "ワークフロースナップショットを 1 件確認",
        "cli.help.workflow.root": "ワークフロージャーナルのルート（既定: .sona）",
        "cli.help.workflow.id": "確認するワークフロースナップショット ID",
        "cli.help.workflow.format": "出力形式",
        "cli.help.service.description": "現在のプロセスで監視されているサービス機能を確認",
        "cli.help.service.status": "表示可能なサービス実行状態を説明",
        "cli.help.service.format": "出力形式",
        "cli.service.statusDetail": (
            "ServiceSupervisor の状態はプロセス内にあります。この単独コマンドでは、"
            "別プロセスが所有するサービスを確認できません。"
        ),
        "cli.help.runtime.description": "モデル、ワークフロー、サービス、信頼状態を確認",
        "cli.help.runtime.status": "読み取り専用の実行状態の概要を表示",
        "cli.help.runtime.format": "出力形式",
        "cli.runtime.status": "実行環境: {status}",
        "cli.runtime.models": "モデル: {count} 件登録",
        "cli.runtime.directGgufModels": (
            "直接登録された GGUF モデル: {count} 件; "
            "このプロセスからロード状態は確認できません"
        ),
        "cli.runtime.workflows": "ワークフロー: {persisted} 件保存、{active} 件アクティブ",
        "cli.runtime.services": "サービス: {status} (現在のプロセスのみ)",
        "cli.runtime.guardian": (
            "Guardian: プロジェクトローカル。`sona guardian check` で確認してください。"
        ),
        "cli.runtime.proof": "Proof: 実行ごとの schema-1 レシート。",
        "cli.runtime.statusUnavailable": "[ERROR] 実行環境の状態を取得できません。",
        "cli.runtime.statusUnavailableHint": (
            "  ヒント: `sona doctor` でインストールを確認し、再試行してください。"
        ),
        "cli.runtime.statusManifestCountLimit": (
            "[ERROR] モデルマニフェストのディレクトリが {count} 件の上限を超えています。"
        ),
        "cli.runtime.statusManifestByteLimit": (
            "[ERROR] モデルマニフェストが {limit} バイトの上限を超えています。"
        ),
        "cli.runtime.statusManifestAggregateLimit": (
            "[ERROR] モデルマニフェストのディレクトリが合計 {limit} バイトの上限を超えています。"
        ),
        "cli.runtime.statusManifestLimitHint": (
            "  ヒント: ワークスペースのモデルマニフェストを減らしてから再試行してください。"
        ),
        "cli.service.statusUnavailable": "[ERROR] サービスの状態を取得できません。",
        "cli.service.statusUnavailableHint": (
            "  ヒント: Sona プロセスを再起動してから状態を再確認してください。"
        ),
        "cli.help.govern.description": "ガバナンスポリシーを検証して説明",
        "cli.help.govern.validate": "ガバナンスポリシーを検証",
        "cli.help.govern.policyPath": "ポリシーファイルへのパス",
        "cli.help.govern.check": "ガバナンスポリシーに照らしてタスクを確認",
        "cli.help.govern.explain": "タスクに対するポリシー判断を説明",
        "cli.help.govern.task": "評価するタスク",
        "cli.help.govern.provider": "評価するプロバイダー ID",
        "cli.help.govern.model": "評価するモデル ID",
        "cli.help.govern.capability": "要求する機能 ID",
        "cli.help.govern.format": "出力形式",
        "cli.help.govern.audit": "監査イベントを一覧表示",
        "cli.help.govern.last": "表示するイベントの最大数",
        "cli.help.govern.showPolicy": "有効なガバナンスポリシーを表示",
        "cli.help.info.aiStatus": "AI 機能の状態を表示",
        "cli.help.command.transpile": "Sona を Python にトランスパイル",
        "cli.help.command.proof": "Proof Mode のレシートを生成、検査、検証",
        "cli.proof.commandRequired": (
            "[ERROR] Proof コマンドがありません。ヘルプ: sona proof --help"
        ),
        "cli.proof.commandFailure": (
            "[ERROR] Proof コマンドを安全に完了できませんでした。"
        ),
        "cli.doctor.commandFailure": (
            "[ERROR] システム診断を安全に完了できませんでした。"
        ),
        "cli.buildInfo.commandFailure": (
            "[ERROR] ビルド情報を利用できません。"
        ),
        "cli.perfLog.commandFailure": (
            "[ERROR] パフォーマンスイベントを安全に記録できませんでした。"
        ),
        "cli.perfLog.disabled": (
            "[INFO] パフォーマンスログは無効です（SONA_PERF_LOGS=1 を設定）。"
            "ファイルは書き込まれていません。"
        ),
        "cli.perfLog.logged": (
            "[OK] パフォーマンスイベント '{event}' を記録しました: {directory}"
        ),
        "cli.guardian.commandRequired": (
            "[ERROR] Guardian コマンドがありません。ヘルプ: sona guard --help"
        ),
        "cli.guardian.proofCommandRequired": (
            "[ERROR] Guardian Proof コマンドがありません。 "
            "ヘルプ: sona guardian proof --help"
        ),
        "cli.help.command.guardian": (
            "信頼されたワークフローに対するプロジェクトローカルのポリシーと "
            "ベースラインを確認"
        ),
        "cli.help.command.doctor": "環境と機能の準備状況を診断",
        "cli.help.command.examples": "同梱された検証済みの例を一覧表示または実行",
        "cli.help.command.learn": "レッスンを確認するか、実際のランタイムで明示的に練習",
        "cli.help.examples.json": "例の一覧を JSON で出力",
        "cli.help.examples.run": "一時ワークスペースで同梱例を 1 つ実行",
        "cli.help.examples.name": "同梱例の名前",
        "cli.help.examples.runJson": "例の結果を JSON で出力",
        "cli.examples.title": "Sona のサンプル",
        "cli.learn.title": "Sona の学習",
        "cli.examples.run": "実行: {command}",
        "cli.examples.evidence": "Python のサンプルでは Native の実行証拠は生成されません。Native のサンプルにはバージョンの一致する Native Core が必要です。",
        "cli.learn.explore": "学習: {command}",
        "cli.learn.practice": "練習: {command}",
        "cli.learn.familiarity": "習熟状況はローカルで編集できる練習記録であり、理解度の点数ではありません。",
        "cli.examples.example": "サンプル",
        "cli.examples.checks": "チェック",
        "cli.examples.workspace": "作業領域",
        "cli.examples.temporary": "一時",
        "cli.examples.output": "プログラムの出力",
        "cli.examples.integrity": "レシートの有効性は内部の整合性を示すもので、発行元の認証やリモート認証を意味しません。",
        "cli.learn.progress": "進捗",
        "cli.learn.recorded": "ローカルに記録済み",
        "cli.learn.notRecorded": "未記録",
        "cli.learn.progressRule": "練習に合格すると learning と記録されます。習得の証明ではありません。comfortable は維持されます。",
        "cli.help.learn.topic": "レッスンのトピック。run を指定すると練習を実行",
        "cli.help.learn.lesson": "run の後に指定するトピック",
        "cli.help.learn.json": "レッスンまたは練習の結果を JSON で出力",
        "cli.help.learn.projectRoot": "明示的な練習の進捗を保存する既存プロジェクト",
        "cli.help.learn.noProfile": "学習状態を読み書きしない",
        "cli.help.learn.mode": "レッスンのガイダンスモード",
        "cli.help.command.why": "オフラインの Sona Guide カタログで診断を説明",
        "cli.help.why.command": "オフラインの Sona Guide カタログを使って診断を説明",
        "cli.help.why.diagnosticId": "Sona が表示した正確な識別子",
        "cli.help.why.mode": "プロジェクトのガイダンスモードを上書き",
        "cli.help.why.style": "プロジェクトの説明スタイルを上書き",
        "cli.help.why.projectRoot": ".sona/learning.json を読み取るプロジェクトルート",
        "cli.help.why.noProfile": "プロジェクトローカルの Sona Guide 学習プロファイルを無視",
        "cli.help.why.json": "Guide schema-1 応答を出力",
        "cli.help.command.fix": "決定的な Sona ソース編集をプレビューまたは適用",
        "cli.guide.sourceReadWriteError": "ソースファイルを読み書きできませんでした。",
        "cli.guide.sourceReadError": "ソースファイルを読み込めませんでした。",
        "cli.guide.sourceReadHint": (
            "  ヒント: ファイルが存在し、アクセス可能か確認してください。"
        ),
        "cli.help.fix.command": "決定的な Sona Guide のソース編集をプレビューまたは適用",
        "cli.help.fix.file": "検査する Sona ソースファイル",
        "cli.help.fix.rule": (
            "実行する修正ルール。auto は利用可能なコンテキストで安全なルールをすべて使う"
        ),
        "cli.help.fix.diagnosticJson": "正規診断 JSON ファイルのパス、または stdin の場合は -",
        "cli.help.fix.diagnosticId": "ソースに基づく修正用の正規診断識別子",
        "cli.help.fix.name": "診断で報告された未定義名",
        "cli.help.fix.message": "正規診断メッセージ",
        "cli.help.fix.line": "診断の開始行（1 始まり）",
        "cli.help.fix.column": "診断の開始列（1 始まり）",
        "cli.help.fix.endLine": "診断の終了行（1 始まり）",
        "cli.help.fix.endColumn": "診断の終了列（1 始まり）",
        "cli.help.fix.legacyCode": "利用可能な場合の旧 E#### コード",
        "cli.help.fix.apply": "鮮度チェックに通った場合にプレビュー済み編集を書き込む",
        "cli.help.fix.projectRoot": "修正成功後の学習更新に使うプロジェクトルート",
        "cli.help.fix.noProfileUpdate": "決定的な修正成功後に .sona/learning.json を更新しない",
        "cli.help.fix.json": "Guide 修正 schema-1 応答を出力",
        "cli.help.command.focus": "決定的な Focus Mode ルールで正規診断をグループ化",
        "cli.help.focus.command": "決定的な Focus Mode ルールで正規診断をグループ化",
        "cli.help.focus.file": "チェックする Sona ソースファイル",
        "cli.help.focus.density": "表示する診断密度",
        "cli.focus.sourceRequired": "Focus Mode にはソースファイルまたは診断 JSON が必要です。",
        "cli.focus.sourceRequiredHint": ".sona ファイルを指定するか、--diagnostics-json を使用してください。",
        "cli.help.focus.diagnosticsJson": "正規診断 JSON のパス、または stdin の場合は -",
        "cli.help.focus.projectRoot": ".sona/learning.json を読み取るプロジェクトルート",
        "cli.help.focus.noProfile": "プロジェクトローカルの Sona Guide 学習プロファイルを無視",
        "cli.help.focus.json": "Focus schema-1 応答を出力",
        "cli.help.command.guide": "決定的な Sona Guide の設定と学習状態を管理",
        "cli.guide.commandRequired": "SONA-GUIDE-002: Sona Guide コマンドがありません。",
        "cli.guide.commandRequiredHint": (
            "  ヒント: `sona guide profile --help` を試してください。"
        ),
        "cli.help.guide.command": "決定的な Sona Guide の設定と学習状態を管理",
        "cli.help.guide.commands": "Sona Guide コマンド",
        "cli.help.guide.request": "標準入力からオフライン Guide schema-1 JSON リクエストを読み取る",
        "cli.help.guide.sharedJson": "エディターと CLI で共有する JSON を出力",
        "cli.help.guide.fact": "証拠やプロジェクト状態を変更せず、確認済みの事実を説明",
        "cli.help.guide.projectRoot": ".sona/learning.json を含むプロジェクトルート",
        "cli.help.guide.profileJson": "Guide プロファイル schema-1 応答を出力",
        "cli.help.guide.profile": "プロジェクトローカルの Sona Guide プロファイルを表示または更新",
        "cli.help.guide.profileActions": "プロファイル操作",
        "cli.help.guide.profileShow": "有効な Sona Guide プロファイルを表示",
        "cli.help.guide.profileSet": "明示的なガイダンス設定を行う",
        "cli.help.guide.profileReset": "Guide プロファイルを文書化された既定値に戻す",
        "cli.help.guide.profileLearn": "概念への明示的な習熟度を記録",
        "cli.help.guide.concept": "variables などの小文字の概念識別子",
        "cli.help.guide.familiarity": "記録する概念の習熟度",
        "cli.guide.unknownDiagnostic": "この診断識別子に対応する Sona Guide の説明はありません。",
        "cli.guide.unknownDiagnosticHint": "Sona の診断に表示された識別子をそのまま使用してください。元の診断が正式な情報です。",
        "cli.guide.noDeterministicFix": "この入力に適用できる決定的な修正は Sona Guide にありません。",
        "cli.guide.noDeterministicFixHint": "診断の正確な位置を指定するか、ソースを手動で確認してください。",
        "guide.selection.title": "Sona Guide - 選択範囲",
        "guide.selection.staticNote": "静的な説明です。プログラムは実行されていません。",
        "guide.selection.noReviewedConcept": (
            "Guide が説明できるのは、レビュー済みの一部の言語構造です。変数、条件分岐、"
            "ループ、関数、コレクション、または import 文を選択してください。"
        ),
        "cli.help.command.demo": "組み込みの機能紹介プログラムを実行",
        "cli.help.demo.scenario": "実行するシナリオを選択",
        "cli.help.demo.summary": "デモ終了時に構造化された概要を表示",
        "cli.demo.summary.title": "[デモの概要]",
        "cli.demo.start": "[DEMO] 組み込みシナリオ「{scenario}」を実行中",
        "cli.demo.unknownScenario": "[ERROR] 不明なデモシナリオ「{scenario}」",
        "cli.demo.executionFailed": (
            "[ERROR] デモの実行に失敗しました。例外の詳細は省略しました。"
        ),
        "cli.demo.output.welcome": ">>> Sona CLI デモへようこそ",
        "cli.demo.output.restorePoints": "復元ポイント",
        "cli.demo.output.microChunks": "マイクロチャンク",
        "cli.demo.output.localAi": "ローカル AI",
        "cli.demo.output.highlights": "主な特徴:",
        "cli.demo.output.runtimeMetrics": "ランタイム指標:",
        "cli.demo.output.totals": "合計:",
        "cli.demo.output.totalCount": "合計数:",
        "cli.demo.output.clockTick": "時刻:",
        "cli.demo.output.showcaseComplete": "デモが完了しました。",
        "cli.demo.output.pipelineSteps": "パイプラインの手順:",
        "cli.demo.output.statsSummary": "統計の概要:",
        "cli.demo.output.upper": "大文字: ",
        "cli.demo.output.lower": "小文字: ",
        "cli.demo.output.now": "現在:",
        "cli.demo.output.insightsComplete": "インサイトのデモが完了しました。",
        "cli.help.demo.types": "デモ実行時の任意の型チェックモード",
        "cli.help.demo.typesLog": "デモの型ログ詳細度を指定",
        "cli.help.command.profile": "Sona コードの実行をプロファイル",
        "cli.help.command.benchmark": "Sona の性能を計測",
        "cli.help.command.suggest": "AI コード提案を取得",
        "cli.help.command.explain": "AI コード説明を取得",
        "cli.help.command.info": "システム情報を表示",
        "cli.help.command.ai-model": "ローカル AI モデルを管理",
        "cli.help.command.setup": "初回セットアップ用コマンド",
        "cli.help.command.pkg": (
            "パッケージとプロジェクトの補助機能（マニフェスト + ローカルモジュール）"
        ),
        "cli.help.pkg.operations": "パッケージコマンド",
        "cli.help.pkg.init": "現在のディレクトリに sona.json マニフェストを作成",
        "cli.help.pkg.name": "プロジェクト名（既定値: フォルダー名）",
        "cli.help.pkg.version": "プロジェクトのバージョン（既定値: Sona のバージョン）",
        "spm.help.description": "ローカルパスのみを扱う Sona パッケージマネージャー",
        "spm.help.root": "プロジェクトルート（既定値：現在の作業ディレクトリ）",
        "spm.help.commands": "パッケージコマンド",
        "spm.help.showHelp": "ヘルプを表示して終了",
        "spm.help.init": "sona.json マニフェストを作成",
        "spm.help.projectName": "プロジェクト名",
        "spm.help.projectVersion": "プロジェクトのバージョン",
        "spm.help.add": "ローカルパスの依存関係を追加",
        "spm.help.dependencyName": "依存関係名（import 名）",
        "spm.help.dependencyPath": "依存関係のローカルパス（ファイルまたはフォルダー）",
        "spm.help.devDependency": "開発用依存関係として追加",
        "spm.help.install": "ローカル依存関係を準備、検証し、アトミックにインストール",
        "spm.help.installDev": "開発用依存関係もインストール",
        "spm.help.list": "依存関係を一覧表示",
        "spm.help.lock": "決定的な sona.lock.json を生成",
        "spm.help.verify": "インストール済みパッケージと依存関係ロックを検証",
        "spm.help.catalog": "stdlib の MANIFEST.json からモジュールカタログを生成",
        "spm.help.catalogOutput": "出力ファイルのパス",
        "spm.help.catalogVerbose": "すべてのモジュールを表示",
        "cli.help.command.repl": "対話型 REPL を開始",
        "cli.help.command.lock": "sona.lock.json を生成してビルドを決定的にする",
        "cli.help.command.verify": "sona.lock.json の整合性とワークスペースの状態を検証",
        "cli.help.repl.ai": "AI 支援を有効化",
        "cli.repl.starting": "[INFO] Sona REPL を開始しています...",
        "cli.repl.welcome": (
            "Sona REPL v{version} - 終了するには 'exit'、状態を消去するには ':reset' を入力"
        ),
        "cli.repl.reset": "[OK] REPL の状態をリセットしました",
        "cli.repl.goodbye": "[BYE] さようなら！",
        "cli.repl.aiEnabled": "[AI] AI 支援を有効にしました",
        "cli.repl.aiEnableFailed": (
            "[WARN] AI 支援を有効にできませんでした。AI 支援なしで REPL を続行します。"
        ),
        "cli.repl.failed": (
            "[ERROR] Sona REPL でエラーが発生しました。再起動してもう一度お試しください。"
        ),
        "cli.repl.evaluationFailed": "[ERROR] REPL の評価に失敗しました。詳細は表示されません。",
        "cli.typesStatus.title": "=== Sona の型チェック設定 ===",
        "cli.typesStatus.effectiveMode": "有効なモード: {mode}",
        "cli.typesStatus.sourceCli": "設定元: CLI 引数 (--types={mode})",
        "cli.typesStatus.sourceEnvironment": "設定元: 環境変数 (SONA_TYPES={mode})",
        "cli.typesStatus.sourceConfig": "設定元: 設定ファイル (mode={mode})",
        "cli.typesStatus.sourceDefault": "設定元: 既定値 (OFF)",
        "cli.typesStatus.enabled": "型チェック有効: {enabled}",
        "cli.typesStatus.exitOnErrors": "エラー時に終了: {enabled}",
        "cli.typesStatus.logLevel": "ログレベル: {level}",
        "cli.typesStatus.logSink": "ログ出力先: stderr (JSONL)",
        "cli.typesStatus.failed": "[ERROR] 型チェック設定を確認できません。",
        "cli.info.aiStatusHeading": "\n[AI] AI 機能の状態:",
        "cli.info.aiBackend": "   [OK] AI バックエンド: {backend}",
        "cli.info.aiUnavailable": "   [ERROR] AI 機能を利用できません（依存関係がありません）",
        "cli.info.aiStatusFailed": "   [WARN] AI 機能の状態を確認できませんでした。",
        "cli.info.aiReadinessNotChecked": "   [INFO] このコマンドでは AI ランタイムの準備状態を確認しません。",
        "cli.info.title": "[SONA] Sona プログラミング言語",
        "cli.info.version": "   バージョン: {version}",
        "cli.info.aiFeaturesVersion": "   AI 機能バージョン: {version}",
        "cli.info.pythonVersion": "   Python: {version}",
        "cli.info.commandsHeading": "\n[HELP] コマンド:",
        "cli.help.lock.verify": "新規生成せず既存ロックファイルを検証",
        "cli.lock.verifyStarting": "[VERIFY] sona.lock.json を検証中...",
        "cli.lock.verifySucceeded": (
            "[SUCCESS] ロックファイルの検証に成功しました。ワークスペースは一致しています"
        ),
        "cli.lock.verifyFailed": (
            "[FAILED] ロックファイルを検証できませんでした。ワークスペースが一致しません"
        ),
        "cli.lock.generateStarting": "[LOCK] sona.lock.json を生成中...",
        "cli.lock.generateSucceeded": (
            "[SUCCESS] モジュールのチェックサムを含む sona.lock.json を生成しました"
        ),
        "cli.lock.generateFailed": "[FAILED] ロックファイルを生成できませんでした",
        "cli.lock.commandFailure": "[ERROR] ロックファイルコマンドを安全に完了できませんでした。",
        "cli.verify.commandFailure": "[ERROR] ロックファイルの検証に安全に失敗しました。",
        "cli.help.command.keys": "この配布版では認証情報管理を利用できません",
        "cli.help.keys.description": (
            "安全な認証情報保存機能は同梱されていません。"
            "keys 操作は未対応と表示します。"
        ),
        "cli.help.keys.operationUnsupported": (
            "この配布版では未対応です。安全な保存機能は同梱されていません。"
        ),
        "cli.help.keys.operations": "認証情報操作",
        "cli.help.keys.serviceName": "サービス名",
        "cli.keys.hiddenPrompt": "{service} の API キーを入力してください: ",
        "cli.keys.hiddenInputUnavailable": (
            "[ERROR] 非表示入力を利用できないため、認証情報を保存せずに処理を中止しました。"
        ),
        "cli.keys.operationFailed": (
            "[ERROR] 認証情報の操作に失敗しました。機密情報を含む詳細は表示していません。"
        ),
        "cli.keys.endpointConfigured": "エンドポイント: 設定済み",
        "cli.keys.setSucceeded": (
            "[OK] {service} の認証情報を保存しました。キー={masked_key}"
        ),
        "cli.keys.noStoredForService": (
            "[INFO] {service} の保存済み認証情報はありません"
        ),
        "cli.keys.serviceLabel": "サービス: {service}",
        "cli.keys.noCredentialsStored": "[INFO] 保存済みの認証情報はありません",
        "cli.keys.storedServices": "保存済みサービス:",
        "cli.keys.noApiKey": "(api_key なし)",
        "cli.keys.otherKeys": " +ほか{count}個のキー",
        "cli.keys.migrationSucceeded": (
            "[OK] 移行が完了しました。移行={migrated} "
            "スキップ={skipped} エラー={errors}"
        ),
        "cli.keys.migrationLogsHint": "   詳細は移行ログを確認してください。",
        "cli.keys.rotated": (
            "[ROTATE] {service}.{key_name} をローテーションしました: {masked_key}"
        ),
        "cli.keys.missingSubcommand": (
            "[ERROR] keys サブコマンドがないか無効です。次をお試しください: {commands}"
        ),
        "cli.help.keys.apiKey": "API キーまたはシークレットトークン",
        "cli.help.keys.endpoint": "カスタム API エンドポイント / ベース URL",
        "cli.help.keys.rotationKey": "ローテーションするキー名（既定値: api_key）",
        "cli.help.perfLog.event": "イベント名",
        "cli.help.perfLog.durationMs": "任意の時間（ms）",
        "cli.help.perfLog.extraField": "追加の key=value フィールド（繰り返し指定可）",
        "cli.keys.unsupported": (
            "[UNSUPPORTED] この配布版には安全な認証情報保存機能が"
            "含まれていません。"
        ),
        "cli.help.command.ai-plan": "このリリースでは未対応です。計画は生成されません",
        "cli.aiCapabilities.unavailable": (
            "AI 機能コマンド '{command}' は利用できません。"
            "SONA_ENABLE_CAPABILITIES=1 を有効にするか、追加依存関係をインストールしてください: "
            "pip install 'sona-lang[ai]'。"
        ),
        "cli.aiCapabilities.failed": (
            "AI 機能コマンド '{command}' に失敗しました。エラーの詳細は表示しません。"
        ),
        "cli.aiCapabilities.planUnsupported": (
            "ai-plan はこのリリースではサポートされていません。"
            "計画は生成されませんでした。"
        ),
        "cli.aiCapabilities.reviewUnsupported": (
            "ai-review はこのリリースではサポートされていません。"
            "スコアや推奨事項は生成されませんでした。"
        ),
        "cli.help.command.ai-review": "このリリースでは未対応です。成果物のレビューは行いません",
        "cli.help.aiPlan.goal": "目標／目的のテキスト",
        "cli.help.aiPlan.context": "任意のコンテキストテキスト",
        "cli.help.aiReview.file": "レビューする成果物ファイル",
        "cli.help.aiReview.criteria": "カンマ区切りリスト",
        "cli.aiReview.fileNotFound": "[ERROR] レビュー対象ファイルが見つかりません: {file}",
        "cli.help.command.ai": "実験的な構造化開発者インテリジェンスタスク",
        "cli.ai.commandRequired": (
            "[ERROR] AI コマンドがありません。ヘルプ: sona ai task --help"
        ),
        "cli.help.ai.description": "実験的な構造化開発者インテリジェンスタスク",
        "cli.help.ai.task": "プレビューを先に行う開発タスクを実行",
        "cli.help.ai.taskType": "実行するタスクの種類",
        "cli.help.ai.instruction": "タスクへの指示",
        "cli.help.ai.file": "対象ファイルへのパス（複数指定可能）",
        "cli.help.ai.provider": "AI プロバイダー ID",
        "ai.providerFailure": (
            "選択した AI プロバイダーへの要求に失敗しました。設定を確認してください。"
            "機密情報は表示されません。"
        ),
        "ai.advancedHelperUnavailable": (
            "この高度な AI ヘルパーはこのリリースでは利用できません。"
            "処理は実行されていません。"
        ),
        "cli.ai.requestFailure": (
            "AI タスクリクエストを読み取るか検証できませんでした。ファイルまたは JSON を確認してください。"
            "機密情報は表示されません。"
        ),
        "cli.ai.task.receiptPath": "レシート: {path}",
        "cli.help.ai.model": "AI モデル ID",
        "cli.help.ai.request": "パスまたは stdin の '-' から schema-1 リクエストを読み込む",
        "cli.help.ai.format": "出力形式",
        "cli.help.ai.noReceipt": "ローカルタスクレシートを書き込まない",
        "cli.help.command.workflow": "永続化されたワークフロー状態を再開せずに確認",
        "cli.help.command.service": "現在のプロセスで監視されるサービス機能を確認",
        "cli.help.command.runtime": "モデル、ワークフロー、サービス、信頼状態を確認",
        "cli.help.command.govern": "ガバナンスポリシーを検証して説明",
        "cli.help.command.ai-mode": "ローカル AI モードの機能を有効化または確認",
        "cli.help.command.probe": "軽量なセキュリティ／ポリシープローブまたは標準ライブラリを検査",
        "cli.help.command.guard": "Guardian のプロジェクト耐障害コマンド",
        "cli.help.guard.operations": "Guardian の操作",
        "cli.help.guard.projectRoot": "保護するプロジェクトのルート（既定は現在のディレクトリ）",
        "cli.help.guard.init": "プロジェクトルートに Guardian を初期化",
        "cli.help.guard.status": "Guardian の状態を表示",
        "cli.help.guard.verify": "信頼済みベースラインとの差異を検出",
        "cli.help.guard.check": "読み取り専用 Guardian 検証の互換エイリアス",
        "cli.help.guard.explain": "Guardian ワークフローの状態と次の手順を説明",
        "cli.help.guard.doctor": "Guardian の準備状態とポリシー状態を表示",
        "cli.help.guard.diff": "差異の概要を表示",
        "cli.help.guard.graph": "Guardian PARG 依存関係グラフを表示",
        "cli.help.guard.audit": "ローカル Guardian 監査履歴を表示",
        "cli.help.guard.verify.runValidation": "init 時に記録された信頼済み検証コマンドを実行",
        "cli.help.guard.audit.limit": "表示する監査記録の最大数",
        "cli.help.guard.snapshot": "Guardian スナップショットを作成",
        "cli.help.guard.snapshot.name": "任意のスナップショットラベル",
        "cli.help.guard.quarantine": "疑わしいファイルをローカル隔離領域へコピー",
        "cli.help.guard.quarantine.paths": "隔離する相対パス（任意）",
        "cli.help.guard.quarantine.reason": "隔離の理由",
        "cli.help.guard.rollback": "最後に正常と確認されたスナップショットを復元",
        "cli.help.guard.rollback.snapshotId": "復元するスナップショット ID",
        "cli.help.guard.rollback.dryRun": "ロールバックをプレビュー（既定）",
        "cli.help.guard.rollback.apply": "承認済みロールバック計画を適用",
        "cli.help.guard.rollback.approve": "このロールバックを承認",
        "cli.help.guard.heal": "Guardian の復旧を提案または適用",
        "cli.help.guard.heal.apply": "疑わしい状態を隔離し、最後に正常と確認されたスナップショットを復元",
        "cli.help.guard.heal.approve": "この修復を承認",
        "cli.help.guard.repair": "Guardian 修復の互換名",
        "cli.help.guard.repair.apply": "承認済み修復計画を適用",
        "cli.help.guard.repair.approve": "この修復を承認",
        "cli.help.guard.report": "Guardian レポートを出力",
        "cli.help.guard.report.json": "JSON レポートを出力",
        "cli.help.guard.proof": "Proof Mode レシートを検証、証明、レビュー",
        "cli.help.guard.proof.operations": "Proof Mode 操作",
        "cli.help.guard.proof.verify": "Guardian にバインドされた Proof Mode レシートを検証",
        "cli.help.guard.proof.attest": "検証に成功した Guardian バインド済み Proof Mode レシートを記録",
        "cli.help.guard.proof.receipt": "Proof Mode レシートのパス",
        "cli.help.guard.proof.review": "検証済み Proof の事実をガバナンス下で助言分析",
        "cli.help.guard.proof.provider": "ollama や deterministic などのガバナンス対象プロバイダー ID",
        "cli.help.guard.proof.model": "任意の登録済みモデル ID",
        "cli.help.guard.proof.allowNetwork": "設定済みリモートプロバイダーを明示的に許可（ローカル Ollama では不要）",
        "cli.help.guard.proof.history": "Proof Mode の証明記録を表示",
        "cli.help.guard.proof.limit": "表示する証明記録の最大数",
        "cli.help.probe.target": "プローブ対象（stdlib、accessibility、guardian）",
        "cli.help.probe.category": "マニフェストのカテゴリで stdlib 出力を絞り込む",
        "cli.help.probe.stability": "安定性グループで stdlib 出力を絞り込む",
        "cli.help.probe.profile": "プロファイルでアクセシビリティ出力を絞り込む",
        "cli.help.probe.text": "解析する任意のインラインテキスト",
        "cli.probe.stdlibFailure": (
            "[ERROR] 標準ライブラリのプローブを安全に完了できませんでした。"
        ),
        "cli.probe.accessibilityFailure": (
            "[ERROR] アクセシビリティのプローブを安全に完了できませんでした。"
        ),
        "cli.probe.guardianFailure": (
            "[ERROR] Guardian のプローブを安全に完了できませんでした。"
        ),
        "cli.probe.policyFailure": (
            "[ERROR] ポリシーのプローブを安全に完了できませんでした。"
        ),
        "cli.help.command.build-info": "機能フラグとサブシステムの状態を表示",
        "cli.help.command.perf-log": "パフォーマンスイベントを記録（SONA_PERF_LOGS=1 が必要）",
        "cli.help.proof.description": (
            "Native Core でプライバシーに配慮した実行証拠を含むレシートを生成するか、"
            "既存のレシートを検証・検査します。生成時に Python へ切り替わることはありません。"
        ),
        "cli.help.proof.generation": "生成:",
        "cli.help.proof.allowFsRead": "ファイルシステムの読み取りを許可",
        "cli.help.proof.allowFsWrite": "ファイルシステムへの書き込みを許可",
        "cli.help.proof.allowNetwork": "ポリシーに従ってネットワークを許可",
        "cli.help.proof.guardianRoot": "初期化済みの Guardian プロジェクトにバインド",
        "cli.help.proof.summary": "人が読める結果の要約を表示",
        "cli.help.proof.limitations": (
            "レシートは上書きされません。schema-1 の自己ハッシュは整合性を検査しますが、"
            "作成者、実行ホスト、署名者を認証しません。"
        ),
        "cli.help.proof.diff": "プログラムを実行せずに検証済みのレシートを比較します",
        "multiverse.help": "SIMULATED: ローカルの Native で 3 つの仮想世界を比較します",
        "multiverse.source": "ローカルの .sona ソースファイル",
        "multiverse.scenario": "組み込みシナリオ: save-game",
        "multiverse.scope": "仮想ファイルのみを使用します。実行の証明ではありません。",
        "multiverse.summary": "{profile}  |  {status}  |  書き込み: {grant}  |  stdout: {size} B",
        "multiverse.completed": "完了",
        "multiverse.write_denied": "書き込み拒否",
        "multiverse.storage_full": "書き込み失敗（容量不足）",
        "multiverse.program_error": "プログラムエラー",
        "multiverse.granted": "許可",
        "multiverse.denied": "拒否",
        "multiverse.same": "normal と異なるイベントはありません。",
        "multiverse.first": "最初の差異はイベント {index}: {before} → {after}",
        "multiverse.end": "記録終了",
        "multiverse.runner_unavailable": "SONA_NATIVE_BINARY で対応するシミュレーター付きの Native を指定してください。",
        "multiverse.invalid_source": "ローカルの .sona ファイルの変更、構文、読み取り権限を確認してください。",
        "multiverse.invalid_scenario": "--scenario save-game を使用してください。",
        "multiverse.unsupported": "この操作またはインポートはシミュレーションでサポートされていません。",
        "multiverse.limit_exceeded": "制限を超えました。より小さいプログラムを試してください。",
        "multiverse.cancelled": "シミュレーションをキャンセルしました。",
        "multiverse.internal_error": "シミュレーションに失敗しました。比較できません。",
        "cli.help.proof.diffExit": "記録された動作が変化した場合は終了コード 3 を返します",
        "proof.diff.error": "PROOF-DIFF-001: 比較に失敗し、結果は生成されませんでした。",
        "proof.diff.invalid": "レシート {side} を拒否しました: {id} [{code}]",
        "proof.diff.title": "Sona Proof Diff · レシート比較",
        "proof.diff.before": "比較元",
        "proof.diff.after": "比較先",
        "proof.diff.streams": "出力の変更: {streams}",
        "proof.diff.sameOutput": "stdout と stderr のダイジェストとサイズが一致します。",
        "proof.diff.grants": "権限の変更",
        "proof.diff.off": "拒否",
        "proof.diff.on": "許可",
        "proof.diff.first": "最初に異なる効果: {index}",
        "proof.diff.order": "効果の順序だけが変わりました。",
        "proof.diff.unknown": "未分類の操作が変わりました。ラベルは非表示です。",
        "proof.diff.context": "コンテキストの変更: {fields}",
        "proof.diff.changed": "記録された動作が変わりました。",
        "proof.diff.same": "比較した観測結果に変更はありません。",
        "proof.diff.limits": "記録された効果のみ。対象は比較できません。Guardian の信頼状態は未確認です。",
        "proof.diff.coverage": "確認範囲の制限: {flags}",
        "cli.help.proof.verify": (
            "レシート構造、正規化バイト列、自己ハッシュを検証"
        ),
        "cli.help.proof.inspect": (
            "先に検証し、記録されたランタイムと効果の情報を表示"
        ),
        "cli.help.proof.receiptArg": "Proof Mode レシートへのパス",
        "cli.help.proof.jsonArg": "機械可読 JSON を出力",
        "cli.help.guardian.description": (
            "Guardian はローカルの機能ポリシーとレビュー済みのベースラインを管理します。"
            "init の後、Guardian に紐付く Proof Mode の実行前に check と explain を使います。"
        ),
        "cli.help.guardian.formatArg": (
            "出力形式。auto は端末ではテキスト、リダイレクト時は JSON を使用"
        ),
        "cli.help.guardian.beginner": "初めての方へ:",
        "cli.help.guardian.readOnly": (
            "check と explain は読み取り専用です。プロジェクト状態を変更するコマンドには、"
            "文書化された適用と承認の制御が必要です。"
        ),
        "cli.help.guardian.init": (
            "ポリシー、信頼済みベースライン、スナップショット、ローカル監査状態を作成"
        ),
        "cli.help.guardian.status": "初期化とサーキットブレーカーの状態を表示",
        "cli.help.guardian.verify": "現在のプロジェクト状態を信頼済みベースラインと比較",
        "cli.help.guardian.check": (
            "ポリシー、ベースライン、ドリフト、Proof Mode の読み取り専用準備チェック"
        ),
        "cli.help.guardian.explain": (
            "機能の判断、警告、安全な次の操作を説明"
        ),
        "cli.help.guardian.diff": "信頼済みベースラインとの差分を簡潔に表示",
        "cli.help.guardian.doctor": "Guardian の設定と準備状況を診断",
        "cli.help.guardian.graph": "プロジェクトの関係グラフを作成",
        "cli.help.guardian.audit": "Guardian の最近の監査記録を表示",
        "cli.help.guardian.heal": "隔離と復旧のガバナンス付きワークフローをプレビューまたは適用",
        "cli.help.guardian.repair": "ガバナンス付き復旧ワークフローの互換名",
        "cli.help.guardian.rollback": "信頼済みスナップショットの復元をプレビューまたは実行",
        "cli.help.guardian.history": "Guardian の最近の監査履歴を表示",
        "cli.help.guardian.snapshot": "新しいプロジェクトスナップショットを作成",
        "cli.help.guardian.quarantine": "選択した疑わしいファイルをローカル隔離領域へコピー",
        "cli.help.guardian.report": "Guardian プロジェクトレポートを表示",
        "cli.help.guardian.proof": "Proof Mode レシートを検証、証明、レビュー",
        "cli.help.guardian.proof.verify": (
            "Guardian に紐付く Proof Mode レシートを検証"
        ),
        "cli.help.guardian.proof.attest": (
            "成功した Guardian 紐付け Proof Mode レシートを記録"
        ),
        "cli.help.guardian.proof.review": (
            "検証済み Proof 情報に対してガバナンス付きの助言分析を実行"
        ),
        "cli.help.guardian.proof.history": "Guardian の Proof Mode 履歴を表示",
        "cli.help.guardian.proof.projectRootArg": "Guardian プロジェクトのルート",
        "cli.help.guardian.proof.receiptArg": "Proof Mode レシートへのパス",
        "cli.help.guardian.proof.providerArg": "ガバナンス付きプロバイダー ID",
        "cli.help.guardian.proof.modelArg": "任意の登録済みモデル ID",
        "cli.help.guardian.proof.allowNetworkArg": (
            "設定済みのリモートプロバイダーを明示的に許可します。ローカル Ollama では不要です"
        ),
        "cli.help.guardian.proof.limitArg": "表示する証明の最大件数",
        "cli.help.aiModel.description": (
            "オフライン AI 用のローカル Ollama モデルを管理"
        ),
        "cli.help.aiMode.action": (
            "キャッシュ／サーキットブレーカー補助機能を確認、有効化、または無効化"
        ),
        "cli.help.aiMode.model": "有効化時に確認するモデル（既定値: {model}）",
        "cli.help.aiMode.persist": (
            "キャッシュ／サーキットブレーカーの設定を ~/.sona/ai-mode.json に保存"
        ),
        "cli.help.aiModel.operations": "AI モデル操作",
        "cli.help.aiModel.status": "必要なモデルがインストール済みか確認",
        "cli.help.aiModel.pull": "Ollama を使って必要なモデルをダウンロード",
        "cli.help.aiModel.inspectArg": "確認するモデル名（既定: {model}）",
        "cli.help.aiModel.downloadArg": "ダウンロードするモデル名（既定: {model}）",
        "cli.help.model.description": "ローカル GGUF モデルと AI プロバイダー記述子を管理",
        "cli.help.model.list": "ローカル GGUF モデルとプロバイダー記述子を一覧表示",
        "cli.help.model.add": "ローカル GGUF モデルファイルを登録",
        "cli.help.model.inspect": "モデルを読み込まずにメタデータとローカル実行環境を確認",
        "cli.help.model.remove": "モデルファイルを削除せずにレジストリから削除",
        "cli.help.model.default": "既定のローカル GGUF モデルを選択",
        "cli.help.model.register": "schema-1 モデルマニフェストを登録",
        "cli.help.model.test": "モデル設定を検証",
        "cli.help.model.health": "モデルレジストリの状態を表示",
        "cli.help.model.pathArg": "既存の GGUF モデルファイルへのパス",
        "cli.help.model.idArg": "安定したモデル ID",
        "cli.help.model.addId": "安定したモデル ID（既定では正規化したファイル名）",
        "cli.help.model.contextArg": "宣言するコンテキストトークン上限（既定: 4096）",
        "cli.help.model.setDefaultArg": "登録後、このモデルを既定に設定",
        "cli.help.model.verifyHashArg": "モデルの確認時にファイルのハッシュを計算",
        "cli.help.model.deviceArg": "デバイスの選択（auto、cpu、cuda）",
        "cli.help.model.architectureArg": "モデルのアーキテクチャラベル",
        "cli.help.model.quantizationArg": "モデルの量子化ラベル",
        "cli.help.model.manifestArg": "schema-1 モデルマニフェストへのパス",
        "cli.help.model.scopeArg": "登録範囲（workspace または user）",
        "cli.model.list.empty": "登録済みのローカル GGUF モデルはありません。",
        "cli.model.list.default": "（既定）",
        "cli.model.list.providers": "登録されている AI プロバイダー記述子: {count} 件",
        "cli.model.inspect.title": "Sona モデルの検査",
        "cli.model.inspect.model": "モデル: {value}",
        "cli.model.inspect.name": "名前: {value}",
        "cli.model.inspect.format": "形式: GGUF v{version}",
        "cli.model.inspect.size": "サイズ: {value}",
        "cli.model.inspect.architecture": "アーキテクチャ: {value}",
        "cli.model.inspect.quantization": "量子化: {value}",
        "cli.model.inspect.contextDeclared": (
            "コンテキスト: 設定 {configured} トークン、宣言 {declared} トークン"
        ),
        "cli.model.inspect.contextUnknown": (
            "コンテキスト: 設定 {configured} トークン、モデル上限は不明"
        ),
        "cli.model.inspect.runtime": "ランタイム: {value}",
        "cli.model.inspect.device": "デバイス: {value}（実効: {effective}）",
        "cli.model.inspect.gpuOffload": "GPU オフロード: {value}",
        "cli.model.inspect.cpu": "CPU: {model}（論理 CPU {count} 個）",
        "cli.model.inspect.ram": "物理 RAM: {value}",
        "cli.model.inspect.accelerator": "アクセラレーター: {value}",
        "cli.model.inspect.integrity": "整合性: {value}",
        "cli.model.inspect.preflight": "事前確認: {value}",
        "cli.model.inspect.note": (
            "注: 事前確認で検証するのはファイルメタデータと宣言されたデバイス設定のみです。"
            "モデルの読み込み成功、利用可能なメモリ、アーキテクチャ対応、性能は保証しません。"
        ),
        "cli.model.value.unknown": "不明",
        "cli.model.runtime.version": "llama.cpp {version}",
        "cli.model.runtime.unavailable": "llama.cpp は利用できません",
        "cli.model.gpuOffload.available": "ビルドで利用可能",
        "cli.model.gpuOffload.notCompiled": "未コンパイル",
        "cli.model.accelerator.notDetected": "未検出",
        "cli.model.integrity.verified": "検証済み",
        "cli.model.integrity.mismatch": "不一致",
        "cli.model.integrity.notRecomputed": "記録済み、再計算なし",
        "cli.model.integrity.noHash": "ハッシュ未記録",
        "cli.model.preflight.passed": "事前確認に合格",
        "cli.model.preflight.runtimeUnavailable": "ランタイムを利用できません",
        "cli.model.preflight.blocked": "ブロック",
        "cli.model.preflight.blockerItem": "  - {detail}",
        "cli.model.preflight.warningItem": "  ! {detail}",
        "cli.model.preflight.metadataUnavailable": "有効な GGUF メタデータを確認できませんでした。",
        "cli.model.preflight.noTensors": "GGUF ファイルにモデルテンソルがありません。",
        "cli.model.preflight.architectureMismatch": (
            "登録されたアーキテクチャが GGUF メタデータと一致しません。"
        ),
        "cli.model.preflight.contextExceeded": (
            "設定したコンテキストが GGUF のアーキテクチャ上限を超えています。"
        ),
        "cli.model.preflight.cudaUnavailable": (
            "CUDA が選択されましたが、この llama.cpp ビルドは GPU オフロードに対応していません。"
        ),
        "cli.model.preflight.nvidiaUnavailable": (
            "CUDA が選択されましたが、NVIDIA GPU が検出されませんでした。"
        ),
        "cli.model.preflight.ramWarning": (
            "モデルファイルが検出された物理 RAM より大きいため、ページングや読み込み失敗の可能性があります。"
        ),
        "cli.model.preflight.vramWarning": (
            "モデルファイルが最初に検出された GPU の VRAM より大きく、全量オフロードできない可能性があります。"
        ),
        "cli.usage.error": "SonaUsageError: {detail}",
        "cli.usage.invalidChoice": (
            "{argument} 引数: 無効な選択肢 {value}（次から選択: {choices}）"
        ),
        "cli.usage.requiredArguments": "必須の引数が不足しています: {arguments}",
        "cli.usage.unrecognizedArguments": "認識できない引数: {arguments}",
        "spm.error.prefix": "エラー",
        "spm.error.genericFailure": "パッケージコマンドを安全に完了できませんでした。",
        "spm.error.stateFileMissing": "パッケージ状態ファイルが存在しないか、通常のファイルではありません。",
        "spm.error.catalogManifestUnavailable": "標準ライブラリの MANIFEST.json を利用できません。",
        "spm.error.catalogManifestUnreadable": "標準ライブラリの MANIFEST.json を安全に読み取れませんでした。",
        "spm.error.catalogOutputWriteFailed": "カタログを書き込めませんでした。",
        "spm.error.manifestSchema": "マニフェストで spm.schema {schema} を宣言してください。",
        "spm.error.manifestObjectField": "マニフェストのフィールド '{field}' はオブジェクトである必要があります。",
        "spm.error.manifestDependencyName": (
            "依存関係名はドット区切りの Sona 識別子である必要があります。"
        ),
        "spm.error.manifestDependencyRecord": (
            "依存関係 '{name}' はローカルパス形式で指定してください。"
        ),
        "spm.error.manifestDependencyPath": (
            "依存関係 '{name}' には空でないローカルパスが必要です。"
        ),
        "spm.error.manifestDependencyVersion": (
            "依存関係 '{name}' のバージョン値が無効です。"
        ),
        "spm.error.manifestDependencyIntegrity": (
            "依存関係 '{name}' の整合性値が無効です。"
        ),
        "spm.error.manifestDuplicateDependency": (
            "依存関係 '{name}' が重複して宣言されています。"
        ),
        "spm.error.manifestAlreadyDeclared": (
            "依存関係 '{name}' は既に {group} に宣言されています。"
        ),
        "spm.error.stateFileInvalidJson": "{label} は有効な UTF-8 JSON ではありません。",
        "spm.error.stateFileNotObject": "{label} は JSON オブジェクトである必要があります。",
        "spm.error.declaredIntegrityMismatch": (
            "依存関係 '{name}' が宣言された整合性値と一致しません。"
        ),
        "spm.error.stagedIntegrityMismatch": (
            "依存関係 '{name}' のステージ検証に失敗しました。"
        ),
        "spm.error.lockSchemaUnsupported": "ロックファイルのスキーマはサポートされていません。",
        "spm.error.lockAlgorithmUnsupported": (
            "ロックファイルの整合性アルゴリズムはサポートされていません。"
        ),
        "spm.error.lockPackagesNotObject": (
            "ロックファイルの packages フィールドはオブジェクトである必要があります。"
        ),
        "spm.error.lockIncludeDevInvalid": (
            "schema-2 ロックの includeDev 値が無効です。"
        ),
        "spm.error.lockEntryNotObject": "ロック項目 '{name}' はオブジェクトである必要があります。",
        "spm.error.lockEntryIncomplete": "ロック項目 '{name}' が不完全です。",
        "spm.error.lockEntryIntegrityInvalid": (
            "ロック項目 '{name}' の整合性値が無効です。"
        ),
        "spm.error.lockEntrySourceMetadataInvalid": (
            "ロック項目 '{name}' のソースメタデータが無効です。"
        ),
        "spm.error.projectRootInvalid": "プロジェクトのルートは存在するディレクトリである必要があります。",
        "spm.error.modulesDirectoryInvalid": (
            "spm.modulesDir はプロジェクト内の安全な相対パスで、メタデータと重複できません。"
        ),
        "spm.error.pathBoundaryViolation": (
            "パスがプロジェクトまたはパッケージの許可された境界を越えています。"
        ),
        "spm.error.symlinkPathForbidden": (
            "SPM ではシンボリックリンクを通るパスを使用できません。"
        ),
        "spm.error.dependencySourceUnavailable": (
            "ローカル依存関係のソースを利用できないか、安全に検査できません。"
        ),
        "spm.error.dependencySourceOverlap": (
            "依存関係のソースをプロジェクトやインストール先と重複させることはできません。"
        ),
        "spm.error.dependencyTreeEntryUnsupported": (
            "依存関係ツリーに通常のファイルまたはディレクトリ以外の項目があります。"
        ),
        "spm.error.installStagingFailed": (
            "インストールの準備に失敗しました。現在のパッケージ状態は変更されていません。"
        ),
        "spm.error.installCommitRolledBack": (
            "インストールの確定に失敗しました。以前の状態に復元しました。"
        ),
        "spm.error.installRecoveryIncomplete": (
            "インストールの確定に失敗し、自動復旧が完了していません。"
        ),
        "spm.error.metadataWriteFailed": (
            "パッケージのメタデータをアトミックに書き込めませんでした。"
        ),
        "spm.error.installTargetsOverlap": (
            "依存関係 '{left}' と '{right}' のインストール先が重複しています。"
        ),
        "spm.init.completed": "マニフェストを初期化しました: {path}",
        "spm.list.empty": "依存関係はありません",
        "spm.add.kind.dependency": "依存関係",
        "spm.add.kind.devDependency": "開発用依存関係",
        "spm.add.completed": "{kind}を追加しました: '{name}' -> {path}",
        "spm.install.item": "インストール済み: {name}",
        "spm.install.modulesDir": "モジュールディレクトリ: {path}",
        "spm.lock.summary": "ロック: schema-{schema} ({algorithm})",
        "spm.list.item": "{name} -> {path}",
        "spm.lock.completed": (
            "{count} 個のパッケージを {filename} に {algorithm} でロックしました"
        ),
        "spm.verify.count": "検証済み: {count} 件 OK",
        "spm.verify.missingHeading": "不足 ({count}):",
        "spm.verify.integrityHeading": "整合性の不一致 ({count}):",
        "spm.verify.integrityItem": (
            "  - {name}: 期待値 {expected}..., 実際 {actual}..."
        ),
        "spm.verify.manifestHeading": "マニフェストの不一致 ({count}):",
        "spm.verify.success": "すべてのパッケージを検証しました。",
        "spm.catalog.written": "カタログを書き込みました: {path}",
        "spm.catalog.title": "Sona stdlib v{version}",
        "spm.catalog.moduleCount": "モジュール合計: {count}",
        "spm.catalog.categories": "カテゴリ: {categories}",
        "spm.catalog.modulesHeading": "モジュール:",
        "spm.catalog.moduleItem": "  [{category}] {name}{suffix}",
        "cli.usage.hint": "  ヒント: 使用可能なコマンドは 'sona --help' で確認できます。",
        "cli.check.fileNotFound": "ファイルが見つかりません: {file}",
        "cli.check.notRegularFile": "チェック対象は通常のファイルではありません: {file}",
        "cli.check.notRegularFileHint": (
            "  ヒント: .sona または .smod ファイルのパスを指定してください。"
        ),
        "cli.check.pathHint": "  ヒント: パスを確認して、もう一度実行してください。",
        "cli.check.syntaxPassed": "[OK] {file} の構文チェックに成功しました",
        "cli.check.syntaxFailed": "[ERROR] {file} の構文チェックに失敗しました",
        "cli.check.parserUnavailable": "[ERROR] ソースまたは正規パーサーを読み込めませんでした。",
        "cli.check.internalFailure": "[ERROR] 構文チェック中に内部エラーが発生しました。",
        "cli.check.warnings": "[WARN] 警告:",
        "cli.check.suggestions": "[HINT] 提案:",
        "cli.format.fileNotFound": "[ERROR] ファイルが見つかりません: {file}",
        "cli.format.alreadyFormatted": "[OK] フォーマット済み: {file}",
        "cli.format.formatted": "[OK] フォーマットしました: {file}",
        "cli.format.failed": "[ERROR] フォーマットエラー: {error}",
        "cli.error.detailsWithheld": "セキュリティのため、エラーの詳細は省略しました。",
        "cli.transpile.fileNotFound": "[ERROR] ファイルが見つかりません: {file}",
        "cli.transpile.failedHeading": "[ERROR] トランスパイルに失敗しました:",
        "cli.transpile.warningsHeading": "[WARN] トランスパイルの警告:",
        "cli.transpile.completed": "[OK] {source} を {output} に変換しました",
        "cli.transpile.failed": "[ERROR] トランスパイルエラー: {error}",
        "cli.doctor.title": "[DOCTOR] Sona Doctor - システムヘルスチェック",
        "cli.doctor.stdlibRoot": "[OK] Stdlib ルート: {path}",
        "cli.doctor.stdlibModules": (
            "[OK] モジュール数: {mods} (ネイティブ {native}, "
            "ネスト {nested}, ユーザー {user})"
        ),
        "cli.doctor.stdlibDiscovery": (
            "[OK] Stdlib の検出: 静的マニフェストのメタデータ"
        ),
        "cli.doctor.stdlibUnavailable": (
            "[WARN] Stdlib: ヘルスチェックを利用できません。詳細は省略しました。"
        ),
        "cli.doctor.details": "[INFO] 詳細な診断:",
        "cli.doctor.modelReadiness": "[AI] オフラインモデルの準備状況:",
        "cli.doctor.model": "モデル {model} は {host} で利用できます",
        "cli.doctor.status": "状態: {status}",
        "cli.doctor.hint": "ヒント: {detail}",
        "cli.doctor.state.notRunning": "未実行",
        "cli.doctor.state.missing": "モデルが見つかりません",
        "cli.doctor.state.error": "エラー",
        "cli.doctor.state.unknown": "不明",
        "cli.doctor.localAiDetailsWithheld": "ローカル AI の診断詳細は省略しました。",
        "cli.doctor.runtimeFeatures": "[AI] ランタイム機能:",
        "cli.doctor.cacheEnabled": "キャッシュ有効: {enabled}",
        "cli.doctor.breakerEnabled": "ブレーカー有効: {enabled}",
        "cli.doctor.enableHint": (
            "ヒント: モデルの準備ができたら 'sona ai-mode enable --persist' を"
            "実行して両方を有効にします。"
        ),
        "cli.doctor.disableHint": (
            "ヒント: 必要に応じて 'sona ai-mode disable' を使って元に戻します。"
        ),
        "cli.doctor.persistedDefaults": (
            "保存済みの既定値 ({path}): キャッシュ={cache}, "
            "ブレーカー={breaker}"
        ),
        "cli.doctor.persistedDefaultsUnset": "保存済みの既定値: 未設定 (保存先 {path})",
        "cli.aiMode.modelStatus": "[AI] モデル状態: {status}",
        "cli.aiMode.status.ready": "準備完了",
        "cli.aiMode.status.notRunning": "未実行",
        "cli.aiMode.status.missing": "モデルが見つかりません",
        "cli.aiMode.status.error": "エラー",
        "cli.aiMode.status.unknown": "不明",
        "cli.aiModel.host": "[AI] Ollama ホスト: {host}",
        "cli.aiModel.ollamaUnavailable": (
            "[WARN] Ollama は実行されていません。{url} からインストールするか起動してください。"
        ),
        "cli.aiModel.detail": "       詳細: {detail}",
        "cli.ollama.detailsWithheld": "安全のため、Ollama の診断詳細は表示していません。",
        "cli.aiModel.ready": "[OK] モデル '{model}' はオフラインモードで使用できます。",
        "cli.aiModel.downloaded": "[OK] モデル '{model}' を正常にダウンロードしました。",
        "cli.aiModel.error": "[ERROR] モデルの確認に失敗しました: {detail}",
        "cli.aiModel.missing": (
            "[WARN] モデル '{model}' がありません。ダウンロードするには '{command}' を"
            "実行してください (約4GB)。"
        ),
        "cli.aiMode.helpersUnavailable": "[ERROR] ローカル AI ヘルパーを利用できません。",
        "cli.aiMode.resolveHint": (
            "      上記の問題を解決してから 'sona ai-mode enable' を再実行してください。"
        ),
        "cli.aiMode.modelSkipped": (
            "[AI] モデル状態: スキップ (disable ではローカルモデルの確認は不要です)"
        ),
        "cli.aiMode.persistIgnored": "[WARN] 'status' では --persist は無視されます。",
        "cli.aiMode.cacheEnabled": "[AI] キャッシュ有効: {enabled}",
        "cli.aiMode.breakerEnabled": "[AI] ブレーカー有効: {enabled}",
        "cli.aiMode.persistedUnset": (
            "[AI] 保存済みの既定値: 未設定 (--persist を付けると保存できます)"
        ),
        "cli.aiMode.targetFile": "      保存先ファイル: {path}",
        "cli.aiMode.persisted": (
            "[AI] 保存済みの既定値 ({path}): キャッシュ={cache}, ブレーカー={breaker}"
        ),
        "cli.aiMode.sessionCleared": "[AI] このプロセスから {keys} を削除しました。",
        "cli.aiMode.sessionEmpty": "[AI] 有効なセッション環境変数はありませんでした。",
        "cli.aiMode.storedBothOff": (
            "[OK] 保存済みの既定値を更新しました: {path} (キャッシュ/ブレーカーはオフ)"
        ),
        "cli.aiMode.storeFailed": (
            "[WARN] ローカル AI の既定値を保存できませんでした。例外の詳細は省略しました。"
        ),
        "cli.aiMode.disablePersistenceFailed": (
            "[WARN] セッション上書きは解除しましたが、保存済みの既定値は変更されていません。"
        ),
        "cli.aiMode.removed": "[OK] 保存済みの既定値を削除しました: {path}",
        "cli.aiMode.noPersisted": "[AI] 保存済みの既定値はありませんでした。",
        "cli.aiMode.removeWindows": "[HINT] 現在のシェルから次の変数を削除してください:",
        "cli.aiMode.removePosix": "[HINT] 次のコマンドで環境変数を削除してください:",
        "cli.aiMode.reverted": (
            "[OK] ローカル AI モードの既定値を元に戻しました。必要に応じて "
            "シェルまたはエディターを再起動してください。"
        ),
        "cli.aiMode.enableWindows": (
            "[HINT] PowerShell で次のコマンドを実行するとキャッシュとブレーカーを "
            "永続的に有効にできます:"
        ),
        "cli.aiMode.enablePosix": (
            "[HINT] シェルで次のコマンドを実行するとキャッシュとブレーカーを有効にできます:"
        ),
        "cli.aiMode.stored": "[OK] 保存済みの既定値を保存しました: {path}",
        "cli.aiMode.verified": (
            "[OK] ローカル AI モードの依存関係を確認しました。必要に応じて "
            "シェルまたはエディターを再起動してください。"
        ),
        "cli.doctor.sessionOverrides": "セッション内の上書き:",
        "cli.doctor.unset": "未設定",
        "cli.doctor.on": "オン",
        "cli.doctor.off": "オフ",
        "guardian.state": "状態",
        "guardian.baseline": "信頼済みベースライン",
        "guardian.proofMode": "Proof モード",
        "guardian.policy": "ポリシー",
        "guardian.capabilities": "機能",
        "guardian.warnings": "警告",
        "guardian.next": "次の手順",
        "proof.titleVerification": "Proof Mode の検証",
        "proof.titleInspection": "Proof Mode の検査",
        "proof.receipt": "レシート",
        "proof.integrity": "完全性",
        "proof.execution": "実行",
        "proof.program": "プログラム",
        "proof.runtime": "ランタイム",
        "proof.engine": "エンジン",
        "proof.pythonInvolved": "関与あり",
        "proof.pythonNotInvolved": "記録された実行には関与していません",
        "proof.fallback": "フォールバック",
        "proof.guardian": "Guardian",
        "proof.schema": "スキーマ",
        "proof.runtimeIdentity": "ランタイム ID",
        "proof.nativeBinary": "ネイティブバイナリ",
        "proof.sourceRevision": "ソースリビジョン",
        "proof.nativeNotRecorded": "この生成元ではネイティブバイナリは記録されていません",
        "proof.revisionNotRecorded": "この生成元ではソースリビジョンは記録されていません",
        "proof.diagnostic": "診断",
        "proof.message": "メッセージ",
        "proof.capabilities": "機能",
        "proof.observedEffects": "観測された効果",
        "proof.none": "なし",
        "proof.programIdentity": "プログラム ID",
        "proof.source": "ソース",
        "proof.container": "コンテナ",
        "proof.outputIdentity": "出力 ID",
        "proof.stdout": "標準出力",
        "proof.stderr": "標準エラー出力",
        "proof.receiptIdentity": "レシート ID",
        "proof.generated": "生成日時",
        "proof.hash": "ハッシュ",
        "proof.sourceBackedBytecode": "ソースに基づくバイトコード",
    },
    "zh-CN": {
        "cli.help.description": "Sona v{version}：简单程序，可选择生成执行证据",
        "runtime.diagnostic.undefinedName": "未定义名称“{name}”。",
        "runtime.diagnostic.undefinedNameHint": "请先声明该名称再使用它。",
        "runtime.diagnostic.notCallable": "{type_name} 类型的对象不可调用。",
        "runtime.diagnostic.notCallableHint": "请调用函数值，或删除调用括号。",
        "runtime.unexpectedFailure": "发生意外的运行时错误；已省略详细信息。",
        "parser.diagnostic.unsupportedFnKeyword": "Sona 不支持“fn”关键字。",
        "parser.diagnostic.unsupportedFnKeywordHint": "使用“func”声明函数。",
        "setup.azure.cliFailure": "Azure CLI 调用失败：{detail}",
        "setup.azure.parseFailure": "无法解析 Azure CLI 的 JSON：{detail}",
        "setup.azure.loginStarting": "[INFO] 正在登录 Azure。",
        "setup.azure.loginFailed": "Azure 登录失败。请运行“az login”后重试。",
        "setup.azure.noAccount": "未找到 {label}。",
        "setup.azure.accountLabel": "Azure OpenAI 帐户",
        "setup.azure.selectAccount": "请选择 {label}：",
        "setup.azure.chooseNumber": "请输入 1 到 {count} 之间的数字：",
        "setup.azure.invalidSelection": "选择无效，请重试。",
        "setup.azure.keysFailed": "无法获取所选帐户的密钥。",
        "setup.azure.manualTitle": "[INFO] 手动配置 Azure OpenAI",
        "setup.azure.manualIntro": "你需要 Azure OpenAI 终结点、API 密钥和部署名称。",
        "setup.azure.endpointPrompt": "Azure OpenAI 终结点：",
        "setup.azure.endpointRequired": "[ERROR] 必须提供终结点。",
        "setup.azure.apiKeyPrompt": "API 密钥：",
        "setup.azure.apiKeyRequired": "[ERROR] 必须提供 API 密钥。",
        "setup.azure.deploymentPrompt": "部署名称 [{deployment}]：",
        "setup.plannedConfiguration": "计划配置：",
        "setup.azure.endpointLabel": "  终结点：{endpoint}",
        "setup.azure.deploymentLabel": "  部署：{deployment}",
        "setup.dryRun": "[INFO] 试运行：不会写入文件。",
        "setup.configWritten": "[OK] 已保存用户配置：{path}",
        "setup.configUnsafe": "[ERROR] 拒绝替换作为链接或非普通文件的用户配置文件。",
        "setup.envUpdated": "[OK] 已更新工作区 .env：{path}",
        "setup.envUnsafe": "[ERROR] 拒绝更新作为链接或非普通文件的工作区 .env。",
        "setup.azure.keyNotPersisted": (
            "[INFO] API 密钥未保存。请使用进程环境变量，或使用 "
            "--write-env-secret 重新运行。"
        ),
        "setup.azure.manualComplete": "[OK] Azure 手动配置完成。",
        "setup.local.manualTitle": "[INFO] 手动配置本地 AI",
        "setup.local.manualIntro": "此设置使用已下载的 Ollama 模型。",
        "setup.local.modelPrompt": "Ollama 模型 [{model}]：",
        "setup.local.ollamaUnavailable": "[ERROR] Ollama 未运行或无法连接。",
        "setup.local.runtimeDetail": "        详细信息：{detail}",
        "setup.local.startOllama": "        请启动 Ollama，然后重新运行：sona setup manual",
        "setup.local.modelMissing": "[ERROR] Ollama 中未安装模型“{model}”。",
        "setup.local.modelPullSona": "        使用以下命令下载：sona ai-model pull --model {model}",
        "setup.local.modelPullOllama": "        或运行：ollama pull {model}",
        "setup.local.providerLabel": "  提供方：Ollama",
        "setup.local.hostLabel": "  主机：{host}",
        "setup.local.modelLabel": "  模型：{model}",
        "setup.local.manualComplete": "[OK] 本地 AI 手动配置完成。",
        "setup.manualTitle": "[INFO] 手动配置 Sona AI",
        "setup.providerPrompt": "提供方 [azure/local]（按 Enter 使用 Azure）：",
        "setup.azure.cliMissing": "[ERROR] 未找到 Azure CLI。请从 https://aka.ms/azcli 安装。",
        "setup.azure.useManual": "        或运行：sona setup manual",
        "setup.azure.cliNotWorking": "[ERROR] Azure CLI 未找到或无法正常工作。",
        "setup.azure.installOrManual": (
            "        请从 https://aka.ms/azcli 安装，或运行：sona setup manual"
        ),
        "setup.error": "[ERROR] {detail}",
        "setup.azure.failureDetailsWithheld": "[ERROR] Azure 设置安全失败；已省略异常详情。",
        "setup.azure.accountIncomplete": "[ERROR] 所选帐户缺少名称或资源组。",
        "setup.azure.endpointMissing": "[ERROR] 所选帐户没有可见的终结点。",
        "setup.azure.apiKeyMissing": "[ERROR] 未能获取 API 密钥。",
        "setup.azure.complete": "[OK] Azure 配置完成。",
        "cli.help.setup.targets": "设置目标",
        "cli.setup.targetMissing": "[ERROR] 缺少或未知的设置目标。请尝试：",
        "cli.setup.azureExample": "   sona setup azure（使用 Azure CLI）",
        "cli.setup.manualExample": "   sona setup manual（手动输入）",
        "cli.setup.loadFailure": "[ERROR] Sona setup 不可用。请检查安装后重试。",
        "cli.help.setup.azure": "为 Sona 配置 Azure OpenAI",
        "cli.help.setup.manual": "手动配置 Azure OpenAI（无需 Azure CLI）",
        "cli.help.setup.dryRun": "不写入任何文件",
        "cli.help.setup.workspace": "要更新 .env 的工作区目录",
        "cli.help.setup.manualMode": "不使用 Azure CLI 的手动设置",
        "cli.help.setup.writeEnvSecret": "明确允许将提供方密钥写入工作区 .env",
        "cli.help.epilog": (
            "先从普通运行开始（不会生成 Proof 模式回执）：\n"
            "  sona run hello.sona\n"
            "  sona hello.sona\n\n"
            "创建并验证 Native 执行证据：\n"
            "  sona proof hello.sona --receipt hello.sproof --engine native\n"
            "  sona proof verify hello.sproof\n"
            "  sona proof inspect hello.sproof\n\n"
            "添加项目本地策略和可信基线：\n"
            "  sona guardian init --project-root .\n"
            "  sona guardian check --project-root .\n"
            "  sona guardian explain --project-root .\n\n"
            "指南：https://github.com/Bryantad/Sona/tree/main/docs/getting-started"
        ),
        "cli.help.locale": "选择用户可见消息的语言（en、es、ja、zh-CN）",
        "cli.help.usage": "用法： ",
        "cli.help.typesStatus": "显示当前生效的类型检查配置并退出",
        "cli.help.commands": "可用命令",
        "cli.help.positionalArguments": "位置参数",
        "cli.help.optionalArguments": "选项",
        "cli.help.showHelp": "显示此帮助信息并退出",
        "cli.help.showVersion": "显示程序版本号并退出",
        "cli.help.command.run": "运行 Sona 文件且不创建 Proof Mode 收据",
        "cli.help.command.check": "检查 Sona 语法",
        "cli.help.command.format": "格式化 Sona 代码",
        "cli.help.run.file": "要执行的 Sona 文件",
        "cli.help.run.json": "以 JSON 返回执行流和结构化诊断",
        "cli.help.run.safe": "启用安全模式",
        "cli.help.run.compatibility": (
            "前端兼容模式；auto 保留旧版回退行为"
        ),
        "cli.help.run.debug": "启用调试输出",
        "cli.run.debug.executing": "[DEBUG] 正在执行：{file}",
        "cli.pythonExecution.failure": "Python 脚本执行失败；已省略异常详情。",
        "cli.run.debug.safeMode": "安全模式：{state}",
        "cli.run.debug.enabled": "已启用",
        "cli.run.debug.disabled": "已禁用",
        "cli.run.debug.typeChecking": "类型检查：{mode}",
        "cli.run.debug.executionCompleted": "[OK] 执行完成。结果：{result}",
        "cli.run.receiptWriteFailed": (
            "[WARN] 无法写入执行收据；程序结果未受影响。"
        ),
        "cli.run.summary.title": "[运行摘要]",
        "cli.run.summary.file": "文件：{file}",
        "cli.run.summary.interpreter": "解释器：{variant}（{name}）",
        "cli.run.summary.safeMode": "安全模式：{state}",
        "cli.run.summary.duration": "运行时间：{duration}",
        "cli.run.summary.statements": (
            "语句：{statements}（Python 代码块：{python_blocks}，"
            "Python 导出：{python_exports}）"
        ),
        "cli.run.summary.fallback": "回退：{reason}",
        "cli.run.summary.hint": "提示：{hint}",
        "cli.run.summary.types": "类型检查：{mode}（错误={errors}，警告={warnings}）",
        "cli.run.summary.capabilities": "能力 {entries}",
        "cli.run.summary.lastResult": "最后结果：{result}",
        "cli.help.run.errors": "错误输出模式（explain|trace|both）",
        "cli.help.run.types": (
            "类型检查模式（off|warn|on）。优先于 SONA_TYPES 环境变量"
        ),
        "cli.help.run.typesLog": "控制类型检查日志详细程度（all|errors|silent）",
        "cli.help.run.summary": "执行完成后显示结构化摘要",
        "cli.help.run.receipt": "将执行回执 JSON 写入此路径",
        "cli.help.run.receiptEnv": "要写入回执的环境变量键（可重复指定）",
        "cli.help.check.file": "要检查的 Sona 文件",
        "cli.help.check.format": "选择输出格式（text 或 json）",
        "cli.help.format.file": "要格式化的 Sona 文件",
        "cli.help.transpile.file": "要转译的 Sona 文件",
        "cli.help.transpile.output": "输出文件路径",
        "cli.help.transpile.coreOnly": "仅输出核心语法（跳过认知/AI 辅助功能）",
        "cli.help.profile.summary": "分析 Sona 源码结构，不执行程序",
        "cli.help.profile.file": "要进行静态分析的 Sona 文件",
        "cli.help.profile.aiInsights": "生成 AI 洞察",
        "cli.profile.staticStart": "[信息] 分析 Sona 源码（仅静态分析）：{file}",
        "cli.profile.staticTitle": "[结果] 静态源码分析",
        "cli.profile.file": "   文件：{file}",
        "cli.profile.analysisTime": "   分析耗时：{seconds:.6f}秒",
        "cli.profile.notExecuted": "   未执行 Sona 程序。",
        "cli.benchmark.staticStart": "[信息] 仅测量静态分析：{file}",
        "cli.benchmark.staticTitle": "[结果] 静态分析器基准测试（{iterations} 次）：",
        "cli.benchmark.comparisonUnavailable": "没有历史比较数据；未进行版本比较。",
        "cli.help.benchmark.summary": "测量静态源码分析；不会执行 Sona 程序",
        "cli.help.benchmark.file": "要测量其静态分析耗时的 Sona 文件",
        "cli.help.benchmark.compareVersions": "说明没有可用的历史比较数据",
        "cli.help.benchmark.aiRecommendations": "获取 AI 性能建议",
        "cli.help.suggest.file": "要分析的 Sona 文件",
        "cli.help.suggest.cognitive": "侧重认知编程建议",
        "cli.help.suggest.performance": "侧重性能建议",
        "cli.help.suggest.accessibility": "侧重无障碍建议",
        "cli.help.suggest.ai": "使用已配置的 AI 后端；默认使用快速本地分析",
        "cli.help.suggest.format": "输出格式",
        "cli.help.suggest.provider": "要使用的提供方 ID",
        "cli.help.suggest.model": "要使用的模型 ID",
        "cli.help.explain.file": "要解释的 Sona 文件",
        "cli.help.explain.style": "解释风格",
        "cli.help.explain.format": "输出格式",
        "cli.help.explain.provider": "要使用的提供方 ID",
        "cli.help.explain.model": "要使用的模型 ID",
        "cli.help.explain.ai": "使用已配置的 AI 后端；默认使用快速本地分析",
        "cli.help.workflow.description": "检查持久化工作流状态，不会恢复或继续执行",
        "cli.help.workflow.list": "列出已验证的工作流快照",
        "cli.workflow.list.empty": "没有已保存的工作流。",
        "cli.workflow.inspect.title": "工作流 {workflow_id}",
        "cli.workflow.inspect.state": "状态        {state}",
        "cli.workflow.inspect.progress": "进度        {completed}/{total} 个步骤",
        "cli.workflow.inspect.progressValue": "{completed}/{total} 个步骤",
        "cli.workflow.inspect.task": "任务 {task_id}  {state}",
        "cli.workflow.inspect.step": "  {operation}  {state}",
        "cli.workflow.error.unknownId": "[ERROR] 工作流 ID 不存在。",
        "cli.workflow.error.commandRequired": "[ERROR] 缺少工作流命令。请使用 list 或 inspect。",
        "cli.workflow.error.unavailable": "[ERROR] 当前无法检查工作流。",
        "cli.workflow.error.unavailableHint": (
            "  提示：请检查工作流日志的访问权限和完整性，然后重试。"
        ),
        "cli.model.health.available": "可用",
        "cli.model.health.unavailable": "不可用",
        "cli.model.health.disabled": "已禁用",
        "cli.model.health.configured": "已配置",
        "cli.model.health.unsupported": "此版本有意停用该提供方。",
        "cli.model.health.descriptorDisabled": "描述符已禁用。",
        "cli.model.health.deterministicReady": "本地确定性提供方已就绪。",
        "cli.model.health.ollamaReady": "Ollama 正在运行，模型已安装。",
        "cli.model.health.ollamaMissing": "Ollama 已停止或模型未安装。需要手动下载模型。",
        "cli.model.health.pathExists": "配置的本地路径存在。",
        "cli.model.health.pathMissing": "配置的本地路径不存在。",
        "cli.model.health.endpointPresent": "已配置端点，未发送任何请求。",
        "cli.model.health.endpointMissing": "缺少必需的端点配置。",
        "cli.model.commandFailed": "[ERROR] 无法完成模型命令。",
        "cli.model.commandFailedHint": "  提示：请检查模型输入或注册表访问权限，然后重试。",
        "cli.govern.commandFailed": "[ERROR] 无法完成治理命令。",
        "cli.govern.commandFailedHint": "  提示：请检查策略文件和工作区访问权限，然后重试。",
        "cli.enhanced.commandFailed": "[ERROR] 命令执行失败。请检查输入和配置；敏感详情已隐藏。",
        "cli.enhanced.aiOutputUnavailable": "[警告] AI 辅助输出不可用；敏感详情已隐藏。",
        "cli.enhanced.usage.profile": "用法：sona profile <file.sona> [--ai-insights]",
        "cli.enhanced.usage.benchmark": "用法：sona benchmark <file.sona> [--compare-versions] [--ai-recommendations]",
        "cli.enhanced.usage.suggest": "用法：sona suggest <file.sona> [--cognitive] [--performance] [--accessibility] [--ai]",
        "cli.enhanced.usage.explain": "用法：sona explain <file.sona> [--style simple|detailed|cognitive] [--ai]",
        "cli.enhanced.fileNotFound": "[ERROR] 找不到文件：{file}",
        "cli.enhanced.installHint": "        请安装 transformers/torch，或设置 SONA_AI_BACKEND=ollama 并启动 Ollama。",
        "cli.enhanced.aiInsightsUnavailable": "[警告] 缺少依赖，无法生成 AI 分析。",
        "cli.enhanced.aiRecommendationsUnavailable": "[警告] 缺少依赖，无法生成 AI 建议。",
        "cli.enhanced.modeAI": "AI",
        "cli.enhanced.modeLocal": "本地",
        "cli.enhanced.suggest.start": "[信息] 正在生成{mode}建议：{file}",
        "cli.enhanced.explain.start": "[信息] 正在解释代码（{mode}）：{file}",
        "cli.enhanced.style": "风格：{style}",
        "cli.enhanced.profile.analysisHeading": "[分析] 代码分析：",
        "cli.enhanced.profile.lines": "   代码行数：{count}",
        "cli.enhanced.profile.functions": "   函数：{count}",
        "cli.enhanced.profile.classes": "   类：{count}",
        "cli.enhanced.profile.loops": "   循环：{count}",
        "cli.enhanced.profile.conditionals": "   条件分支：{count}",
        "cli.enhanced.profile.cognitiveKeywords": "   认知关键字：{count}",
        "cli.enhanced.insights.heading": "[AI] 分析：",
        "cli.enhanced.insights.performance": "   性能：{suggestion}...",
        "cli.enhanced.insights.goodPatterns": "   [OK] 认知编程模式使用良好",
        "cli.enhanced.insights.addKeywords": "   [建议] 可以添加认知关键字以提高可访问性",
        "cli.enhanced.benchmark.average": "   平均耗时：{seconds:.4f}秒",
        "cli.enhanced.benchmark.minimum": "   最短耗时：{seconds:.4f}秒",
        "cli.enhanced.benchmark.maximum": "   最长耗时：{seconds:.4f}秒",
        "cli.enhanced.benchmark.consistency": "   一致性：{percent:.1f}%",
        "cli.enhanced.recommendations.heading": "[AI] 性能建议：",
        "cli.enhanced.recommendations.wellOptimized": "   代码看起来已得到良好优化",
        "cli.enhanced.performance.unavailable": "性能分析不可用",
        "cli.enhanced.category.cognitive": "认知",
        "cli.enhanced.category.performance": "性能",
        "cli.enhanced.category.accessibility": "可访问性",
        "cli.enhanced.category.other": "其他",
        "cli.enhanced.suggestions.heading": "\n[建议] {category}建议：",
        "cli.enhanced.suggestions.empty": "[信息] 未生成建议。",
        "cli.enhanced.static.wrapLongLines": "换行处理过长的代码行，便于在较窄的编辑器面板中阅读。",
        "cli.enhanced.static.descriptiveNames": "为多词概念使用带分隔符的描述性名称。",
        "cli.enhanced.static.addComments": "为设置、转换和输出部分添加简短注释。",
        "cli.enhanced.static.noAccessibilityIssues": "静态结构分析未发现明显的可访问性问题。",
        "cli.enhanced.explanation.intro": "此代码执行一项 Sona 编程任务。",
        "cli.enhanced.explanation.definedFunctions": "它定义了以下函数：{names}。",
        "cli.enhanced.explanation.imports": "它会在执行主要工作前导入一个或多个模块。",
        "cli.enhanced.explanation.prints": "它会向用户输出内容。",
        "cli.enhanced.explanation.returns": "至少有一个函数会返回计算结果。",
        "cli.enhanced.explanation.conditionalLogic": "它包含条件决策逻辑。",
        "cli.enhanced.explanation.loopLogic": "它通过循环重复执行工作。",
        "cli.enhanced.explanation.structure": "代码结构：",
        "cli.enhanced.explanation.lines": "- {count} 行非空代码",
        "cli.enhanced.explanation.functionCount": "- {count} 个函数定义",
        "cli.enhanced.explanation.loopCount": "- {count} 个循环",
        "cli.enhanced.explanation.conditionalCount": "- {count} 个条件分支",
        "cli.enhanced.explanation.commentMarkers": "- {count} 个注释标记",
        "cli.enhanced.explanation.cognitiveNotes": "认知提示：",
        "cli.enhanced.cognitive.breakSections": "将文件拆分为较小的部分或辅助函数，以便于审查。",
        "cli.enhanced.cognitive.groupFunctions": "将相关函数分组，使每个部分的用途更加明确。",
        "cli.enhanced.cognitive.addComments": "在不明显的步骤附近添加简短注释，以降低理解负担。",
        "cli.enhanced.cognitive.addNote": "可以在最重要的逻辑附近添加简短的 think/focus 提示。",
        "cli.enhanced.cognitive.nameIntermediates": "在复杂分支或循环前，为中间值使用清晰的名称。",
        "cli.enhanced.cognitive.none": "未发现优先级较高的认知方面建议。",
        "cli.enhanced.cognitive.analysisHeading": "[认知] 认知分析：",
        "cli.enhanced.cognitive.complexity": "   复杂度：{value}",
        "cli.enhanced.cognitive.suggestions": "   建议：{items}",
        "cli.enhanced.performance.reviewLoops": "检查循环体中是否有可只计算一次的重复工作。",
        "cli.enhanced.performance.focusImports": "精简导入内容，让启动工作更可预测。",
        "cli.enhanced.performance.profileFirst": "优化前先测量最慢的路径；此文件适合进行性能分析。",
        "cli.enhanced.performance.none": "静态结构分析未发现明显的性能问题。",
        "cli.help.workflow.inspect": "检查一个工作流快照",
        "cli.help.workflow.root": "工作流日志根目录（默认：.sona）",
        "cli.help.workflow.id": "要检查的工作流快照标识符",
        "cli.help.workflow.format": "输出格式",
        "cli.help.service.description": "检查当前进程的受监管服务能力",
        "cli.help.service.status": "说明可见的服务运行时状态",
        "cli.help.service.format": "输出格式",
        "cli.service.statusDetail": (
            "ServiceSupervisor 状态仅存在于当前进程；此独立命令无法观察由其他进程管理的服务。"
        ),
        "cli.help.runtime.description": "检查模型、工作流、服务和信任运行时状态",
        "cli.help.runtime.status": "显示只读运行时摘要",
        "cli.help.runtime.format": "输出格式",
        "cli.runtime.status": "运行时：{status}",
        "cli.runtime.models": "模型：已注册 {count} 个",
        "cli.runtime.directGgufModels": (
            "直接注册的 GGUF 模型：{count} 个；当前进程无法观察其加载状态"
        ),
        "cli.runtime.workflows": "工作流：已持久化 {persisted} 个，活动 {active} 个",
        "cli.runtime.services": "服务：{status}（仅当前进程）",
        "cli.runtime.guardian": (
            "Guardian：项目本地；使用 `sona guardian check` 查询。"
        ),
        "cli.runtime.proof": "Proof：每次执行生成 schema-1 收据。",
        "cli.runtime.statusUnavailable": "[ERROR] 无法获取运行时状态。",
        "cli.runtime.statusUnavailableHint": (
            "  提示：请使用 `sona doctor` 检查安装后重试。"
        ),
        "cli.runtime.statusManifestCountLimit": (
            "[ERROR] 模型清单目录超过 {count} 个清单的数量限制。"
        ),
        "cli.runtime.statusManifestByteLimit": "[ERROR] 模型清单超过 {limit} 字节限制。",
        "cli.runtime.statusManifestAggregateLimit": (
            "[ERROR] 模型清单目录超过 {limit} 字节的总量限制。"
        ),
        "cli.runtime.statusManifestLimitHint": "  提示：请减少工作区模型清单后重试。",
        "cli.service.statusUnavailable": "[ERROR] 无法获取服务状态。",
        "cli.service.statusUnavailableHint": "  提示：请重启 Sona 进程后重新查询状态。",
        "cli.help.govern.description": "验证并说明治理策略",
        "cli.help.govern.validate": "验证治理策略",
        "cli.help.govern.policyPath": "策略文件路径",
        "cli.help.govern.check": "根据治理策略检查任务",
        "cli.help.govern.explain": "说明任务的策略决策",
        "cli.help.govern.task": "要评估的任务",
        "cli.help.govern.provider": "要评估的提供方标识符",
        "cli.help.govern.model": "要评估的模型标识符",
        "cli.help.govern.capability": "所请求的能力标识符",
        "cli.help.govern.format": "输出格式",
        "cli.help.govern.audit": "列出审计事件",
        "cli.help.govern.last": "要显示的最大事件数",
        "cli.help.govern.showPolicy": "显示当前治理策略",
        "cli.help.info.aiStatus": "显示 AI 功能状态",
        "cli.help.command.transpile": "将 Sona 转译为 Python",
        "cli.help.command.proof": "生成、检查并验证 Proof Mode 收据",
        "cli.proof.commandRequired": "[ERROR] 缺少 Proof 命令。帮助：sona proof --help",
        "cli.proof.commandFailure": "[ERROR] 无法安全完成 Proof 命令。",
        "cli.doctor.commandFailure": "[ERROR] 系统诊断无法安全完成。",
        "cli.buildInfo.commandFailure": "[ERROR] 构建信息不可用。",
        "cli.perfLog.commandFailure": "[ERROR] 无法安全记录性能事件。",
        "cli.perfLog.disabled": (
            "[INFO] 性能日志已禁用（请设置 SONA_PERF_LOGS=1）。未写入文件。"
        ),
        "cli.perfLog.logged": "[OK] 性能事件 '{event}' 已记录到 {directory}",
        "cli.guardian.commandRequired": "[ERROR] 缺少 Guardian 命令。帮助：sona guard --help",
        "cli.guardian.proofCommandRequired": (
            "[ERROR] 缺少 Guardian Proof 命令。帮助：sona guardian proof --help"
        ),
        "cli.help.command.guardian": "围绕可信工作流应用项目本地策略和基线检查",
        "cli.help.command.doctor": "诊断环境与功能就绪状态",
        "cli.help.command.examples": "列出或运行随附且已检查的示例",
        "cli.help.command.learn": "浏览课程，或使用真实运行时进行显式练习",
        "cli.help.examples.json": "以 JSON 输出示例列表",
        "cli.help.examples.run": "在临时工作区运行一个随附示例",
        "cli.help.examples.name": "随附示例名称",
        "cli.help.examples.runJson": "以 JSON 输出示例结果",
        "cli.examples.title": "Sona 示例",
        "cli.learn.title": "学习 Sona",
        "cli.examples.run": "运行：{command}",
        "cli.examples.evidence": "Python 示例不会生成 Native 执行证据。Native 示例需要版本匹配的 Native Core。",
        "cli.learn.explore": "探索：{command}",
        "cli.learn.practice": "练习：{command}",
        "cli.learn.familiarity": "熟悉程度是可编辑的本地练习记录，不是掌握程度的评分。",
        "cli.examples.example": "示例",
        "cli.examples.checks": "检查",
        "cli.examples.workspace": "工作区",
        "cli.examples.temporary": "临时",
        "cli.examples.output": "程序输出",
        "cli.examples.integrity": "回执有效只表示内部一致，不代表已验证生成方身份，也不构成远程证明。",
        "cli.learn.progress": "进度",
        "cli.learn.recorded": "已在本地记录",
        "cli.learn.notRecorded": "未记录",
        "cli.learn.progressRule": "练习通过后记录为 learning，不表示已经掌握。已有的 comfortable 状态会保留。",
        "cli.help.learn.topic": "课程主题；使用 'run' 执行练习",
        "cli.help.learn.lesson": "'run' 后面的主题",
        "cli.help.learn.json": "以 JSON 输出课程或练习结果",
        "cli.help.learn.projectRoot": "用于保存显式练习进度的现有项目",
        "cli.help.learn.noProfile": "不读取或写入学习状态",
        "cli.help.learn.mode": "课程指导模式",
        "cli.help.command.why": "使用离线 Sona Guide 目录解释诊断",
        "cli.help.why.command": "使用离线 Sona Guide 目录解释诊断",
        "cli.help.why.diagnosticId": "Sona 输出的准确标识符",
        "cli.help.why.mode": "覆盖项目指导模式",
        "cli.help.why.style": "覆盖项目说明风格",
        "cli.help.why.projectRoot": "用于读取 .sona/learning.json 的项目根目录",
        "cli.help.why.noProfile": "忽略项目本地的 Sona Guide 学习配置",
        "cli.help.why.json": "输出 Guide schema-1 响应",
        "cli.help.command.fix": "预览或应用确定性的 Sona 源码编辑",
        "cli.guide.sourceReadWriteError": "无法读取或写入源文件。",
        "cli.guide.sourceReadError": "无法读取源文件。",
        "cli.guide.sourceReadHint": "  提示：请检查文件是否存在且可访问。",
        "cli.help.fix.command": "预览或应用确定性的 Sona Guide 源代码编辑",
        "cli.help.fix.file": "要检查的 Sona 源文件",
        "cli.help.fix.rule": "要运行的修复规则；auto 会使用当前上下文中所有安全规则",
        "cli.help.fix.diagnosticJson": "规范诊断 JSON 文件路径；从 stdin 读取时使用 -",
        "cli.help.fix.diagnosticId": "用于源代码修复的规范诊断标识符",
        "cli.help.fix.name": "诊断报告的未定义名称",
        "cli.help.fix.message": "规范诊断消息",
        "cli.help.fix.line": "诊断起始行号（从 1 开始）",
        "cli.help.fix.column": "诊断起始列号（从 1 开始）",
        "cli.help.fix.endLine": "诊断结束行号（从 1 开始）",
        "cli.help.fix.endColumn": "诊断结束列号（从 1 开始）",
        "cli.help.fix.legacyCode": "可用时提供旧版 E#### 代码",
        "cli.help.fix.apply": "通过新鲜度检查后写入预览的编辑内容",
        "cli.help.fix.projectRoot": "成功修复后用于更新学习记录的项目根目录",
        "cli.help.fix.noProfileUpdate": "确定性修复成功后不更新 .sona/learning.json",
        "cli.help.fix.json": "输出 Guide 修复 schema-1 响应",
        "cli.help.command.focus": "使用确定性的 Focus Mode 规则归组规范诊断",
        "cli.help.focus.command": "使用确定性的 Focus Mode 规则对规范诊断分组",
        "cli.help.focus.file": "要检查的 Sona 源文件",
        "cli.help.focus.density": "用于展示的诊断密度",
        "cli.focus.sourceRequired": "Focus Mode 需要源文件或诊断 JSON。",
        "cli.focus.sourceRequiredHint": "请提供 .sona 文件，或使用 --diagnostics-json。",
        "cli.help.focus.diagnosticsJson": "规范诊断 JSON 路径；从 stdin 读取时使用 -",
        "cli.help.focus.projectRoot": "用于读取 .sona/learning.json 的项目根目录",
        "cli.help.focus.noProfile": "忽略项目本地的 Sona Guide 学习配置",
        "cli.help.focus.json": "输出 Focus schema-1 响应",
        "cli.help.command.guide": "管理确定性的 Sona Guide 偏好与学习状态",
        "cli.guide.commandRequired": "SONA-GUIDE-002: 缺少 Sona Guide 命令。",
        "cli.guide.commandRequiredHint": (
            "  提示：请尝试 `sona guide profile --help`。"
        ),
        "cli.help.guide.command": "管理确定性的 Sona Guide 偏好设置和学习状态",
        "cli.help.guide.commands": "Sona Guide 命令",
        "cli.help.guide.request": "从标准输入读取离线 Guide schema-1 JSON 请求",
        "cli.help.guide.sharedJson": "输出编辑器和 CLI 共用的 JSON",
        "cli.help.guide.fact": "解释已检查的事实，不更改证据或项目状态",
        "cli.help.guide.projectRoot": "包含 .sona/learning.json 的项目根目录",
        "cli.help.guide.profileJson": "输出 Guide 配置文件 schema-1 响应",
        "cli.help.guide.profile": "显示或更新项目本地的 Sona Guide 配置文件",
        "cli.help.guide.profileActions": "配置文件操作",
        "cli.help.guide.profileShow": "显示生效的 Sona Guide 配置文件",
        "cli.help.guide.profileSet": "设置显式指导偏好",
        "cli.help.guide.profileReset": "将 Guide 配置文件重置为文档规定的默认值",
        "cli.help.guide.profileLearn": "记录显式的概念熟悉度",
        "cli.help.guide.concept": "小写概念标识符，例如 variables",
        "cli.help.guide.familiarity": "要记录的概念熟悉度",
        "cli.guide.unknownDiagnostic": "Sona Guide 没有对此诊断标识符的解释。",
        "cli.guide.unknownDiagnosticHint": "请使用 Sona 诊断中的确切标识符。原始诊断仍是权威信息。",
        "cli.guide.noDeterministicFix": "Sona Guide 找不到适用于此输入的确定性修复。",
        "cli.guide.noDeterministicFixHint": "请提供诊断的准确位置，或手动检查源代码。",
        "guide.selection.title": "Sona Guide - 选区",
        "guide.selection.staticNote": "静态说明；未执行任何程序。",
        "guide.selection.noReviewedConcept": (
            "Guide 目前只支持解释部分已审核的语言结构。请尝试选择变量、条件、循环、"
            "函数、集合或导入语句。"
        ),
        "cli.help.command.demo": "运行内置功能演示程序",
        "cli.help.demo.scenario": "选择要运行的场景",
        "cli.help.demo.summary": "演示结束时显示结构化摘要",
        "cli.demo.summary.title": "[演示摘要]",
        "cli.demo.start": "[DEMO] 正在运行内置场景“{scenario}”",
        "cli.demo.unknownScenario": "[ERROR] 未知的演示场景“{scenario}”",
        "cli.demo.executionFailed": "[ERROR] 演示运行失败；已省略异常详情。",
        "cli.demo.output.welcome": ">>> 欢迎使用 Sona CLI 演示",
        "cli.demo.output.restorePoints": "还原点",
        "cli.demo.output.microChunks": "微块",
        "cli.demo.output.localAi": "本地 AI",
        "cli.demo.output.highlights": "功能亮点：",
        "cli.demo.output.runtimeMetrics": "运行时指标：",
        "cli.demo.output.totals": "总计：",
        "cli.demo.output.totalCount": "总数：",
        "cli.demo.output.clockTick": "时钟时间：",
        "cli.demo.output.showcaseComplete": "演示完成！",
        "cli.demo.output.pipelineSteps": "流程步骤：",
        "cli.demo.output.statsSummary": "统计摘要：",
        "cli.demo.output.upper": "大写：",
        "cli.demo.output.lower": "小写：",
        "cli.demo.output.now": "当前时间：",
        "cli.demo.output.insightsComplete": "洞察演示完成。",
        "cli.help.demo.types": "演示执行的可选类型检查模式",
        "cli.help.demo.typesLog": "控制演示的类型日志详细程度",
        "cli.help.command.profile": "分析 Sona 代码执行",
        "cli.help.command.benchmark": "测试 Sona 性能",
        "cli.help.command.suggest": "获取 AI 代码建议",
        "cli.help.command.explain": "获取 AI 代码解释",
        "cli.help.command.info": "显示系统信息",
        "cli.help.command.ai-model": "管理本地 AI 模型",
        "cli.help.command.setup": "首次设置命令",
        "cli.help.command.pkg": "软件包与项目辅助工具（清单 + 本地模块）",
        "cli.help.pkg.operations": "软件包命令",
        "cli.help.pkg.init": "在当前目录创建 sona.json 清单",
        "cli.help.pkg.name": "项目名称（默认为文件夹名称）",
        "cli.help.pkg.version": "项目版本（默认为 Sona 版本）",
        "spm.help.description": "仅处理本地路径的 Sona 包管理器",
        "spm.help.root": "项目根目录（默认为当前工作目录）",
        "spm.help.commands": "软件包命令",
        "spm.help.showHelp": "显示此帮助信息并退出",
        "spm.help.init": "创建 sona.json 清单",
        "spm.help.projectName": "项目名称",
        "spm.help.projectVersion": "项目版本",
        "spm.help.add": "添加本地路径依赖项",
        "spm.help.dependencyName": "依赖项名称（导入名称）",
        "spm.help.dependencyPath": "依赖项的本地路径（文件或目录）",
        "spm.help.devDependency": "添加为开发依赖项",
        "spm.help.install": "暂存、验证并以原子方式安装本地依赖项",
        "spm.help.installDev": "同时安装开发依赖项",
        "spm.help.list": "列出依赖项",
        "spm.help.lock": "生成确定性的 sona.lock.json",
        "spm.help.verify": "根据依赖锁验证已安装的软件包",
        "spm.help.catalog": "从 stdlib MANIFEST.json 生成模块目录",
        "spm.help.catalogOutput": "输出文件路径",
        "spm.help.catalogVerbose": "显示所有模块",
        "cli.help.command.repl": "启动交互式 REPL",
        "cli.help.command.lock": "生成 sona.lock.json 以支持确定性构建",
        "cli.help.command.verify": "验证 sona.lock.json 完整性和工作区状态",
        "cli.help.repl.ai": "启用 AI 辅助",
        "cli.repl.starting": "[INFO] 正在启动 Sona REPL...",
        "cli.repl.welcome": "Sona REPL v{version} - 输入 'exit' 退出；输入 ':reset' 清除状态",
        "cli.repl.reset": "[OK] REPL 状态已重置",
        "cli.repl.goodbye": "[BYE] 再见！",
        "cli.repl.aiEnabled": "[AI] 已启用 AI 辅助",
        "cli.repl.aiEnableFailed": "[WARN] 无法启用 AI 辅助；REPL 将在不使用 AI 的情况下继续。",
        "cli.repl.failed": "[ERROR] Sona REPL 出错。请重启后重试。",
        "cli.repl.evaluationFailed": "[ERROR] REPL 求值失败；详细信息已隐藏。",
        "cli.typesStatus.title": "=== Sona 类型检查配置 ===",
        "cli.typesStatus.effectiveMode": "当前模式：{mode}",
        "cli.typesStatus.sourceCli": "配置来源：CLI 参数 (--types={mode})",
        "cli.typesStatus.sourceEnvironment": "配置来源：环境变量 (SONA_TYPES={mode})",
        "cli.typesStatus.sourceConfig": "配置来源：配置文件 (mode={mode})",
        "cli.typesStatus.sourceDefault": "配置来源：默认值 (OFF)",
        "cli.typesStatus.enabled": "已启用类型检查：{enabled}",
        "cli.typesStatus.exitOnErrors": "遇到错误时退出：{enabled}",
        "cli.typesStatus.logLevel": "日志级别：{level}",
        "cli.typesStatus.logSink": "日志输出：stderr (JSONL)",
        "cli.typesStatus.failed": "[ERROR] 无法检查类型检查配置。",
        "cli.info.aiStatusHeading": "\n[AI] AI 功能状态：",
        "cli.info.aiBackend": "   [OK] AI 后端: {backend}",
        "cli.info.aiUnavailable": "   [ERROR] AI 功能不可用（缺少依赖项）",
        "cli.info.aiStatusFailed": "   [WARN] 无法检查 AI 功能状态。",
        "cli.info.aiReadinessNotChecked": "   [INFO] 此命令不会检查 AI 运行时是否就绪。",
        "cli.info.title": "[SONA] Sona 编程语言",
        "cli.info.version": "   版本: {version}",
        "cli.info.aiFeaturesVersion": "   AI 功能版本: {version}",
        "cli.info.pythonVersion": "   Python: {version}",
        "cli.info.commandsHeading": "\n[HELP] 命令:",
        "cli.help.lock.verify": "验证现有锁文件，而不是生成新文件",
        "cli.lock.verifyStarting": "[VERIFY] 正在验证 sona.lock.json...",
        "cli.lock.verifySucceeded": "[SUCCESS] 锁文件验证成功，工作区匹配",
        "cli.lock.verifyFailed": "[FAILED] 锁文件验证失败，工作区不匹配",
        "cli.lock.generateStarting": "[LOCK] 正在生成 sona.lock.json...",
        "cli.lock.generateSucceeded": "[SUCCESS] 已生成包含模块校验和的 sona.lock.json",
        "cli.lock.generateFailed": "[FAILED] 未能生成锁文件",
        "cli.lock.commandFailure": "[ERROR] 锁文件命令无法安全完成。",
        "cli.verify.commandFailure": "[ERROR] 锁文件验证安全失败。",
        "cli.help.command.keys": "此发行版不提供凭据管理",
        "cli.help.keys.description": "此发行版未包含安全凭据存储集成；keys 操作会报告不支持。",
        "cli.help.keys.operationUnsupported": "此发行版不支持：未包含安全存储集成。",
        "cli.help.keys.operations": "凭据操作",
        "cli.help.keys.serviceName": "服务名称",
        "cli.keys.hiddenPrompt": "请输入 {service} 的 API 密钥：",
        "cli.keys.hiddenInputUnavailable": "[ERROR] 无法使用隐藏输入；请求已取消，未保存凭据。",
        "cli.keys.operationFailed": "[ERROR] 凭据操作失败；已省略敏感错误详情。",
        "cli.keys.endpointConfigured": "终结点：已配置",
        "cli.keys.setSucceeded": "[OK] 已为 {service} 保存凭据。密钥={masked_key}",
        "cli.keys.noStoredForService": "[INFO] 没有为 {service} 保存凭据",
        "cli.keys.serviceLabel": "服务：{service}",
        "cli.keys.noCredentialsStored": "[INFO] 尚未保存凭据",
        "cli.keys.storedServices": "已保存的服务：",
        "cli.keys.noApiKey": "（无 api_key）",
        "cli.keys.otherKeys": " +{count} 个其他密钥",
        "cli.keys.migrationSucceeded": (
            "[OK] 迁移完成。已迁移={migrated} 已跳过={skipped} 错误={errors}"
        ),
        "cli.keys.migrationLogsHint": "   请查看迁移日志了解详情。",
        "cli.keys.rotated": "[ROTATE] 已轮换 {service}.{key_name}：{masked_key}",
        "cli.keys.missingSubcommand": (
            "[ERROR] 缺少或未知的 keys 子命令。请尝试：{commands}"
        ),
        "cli.help.keys.apiKey": "API 密钥或机密令牌",
        "cli.help.keys.endpoint": "自定义 API 终结点 / 基础 URL",
        "cli.help.keys.rotationKey": "要轮换的密钥名（默认值：api_key）",
        "cli.help.perfLog.event": "事件名称",
        "cli.help.perfLog.durationMs": "可选时长（毫秒）",
        "cli.help.perfLog.extraField": "额外 key=value 字段（可重复）",
        "cli.keys.unsupported": "[UNSUPPORTED] 此发行版未包含安全凭据存储集成。",
        "cli.help.command.ai-plan": "此版本不支持；不会生成计划",
        "cli.aiCapabilities.unavailable": (
            "AI 能力命令 '{command}' 不可用。请启用 SONA_ENABLE_CAPABILITIES=1 "
            "或安装可选依赖：pip install 'sona-lang[ai]'。"
        ),
        "cli.aiCapabilities.failed": (
            "AI 能力命令 '{command}' 执行失败；已省略错误详情。"
        ),
        "cli.aiCapabilities.planUnsupported": (
            "ai-plan 在此版本中不受支持；未生成计划。"
        ),
        "cli.aiCapabilities.reviewUnsupported": (
            "ai-review 在此版本中不受支持；未生成评分或建议。"
        ),
        "cli.help.command.ai-review": "此版本不支持；不会审查任何制品",
        "cli.help.aiPlan.goal": "目标/目的文本",
        "cli.help.aiPlan.context": "可选上下文文本",
        "cli.help.aiReview.file": "要审查的制品文件",
        "cli.help.aiReview.criteria": "逗号分隔列表",
        "cli.aiReview.fileNotFound": "[ERROR] 未找到待审查的文件：{file}",
        "cli.help.command.ai": "实验性的结构化开发者智能任务",
        "cli.ai.commandRequired": "[ERROR] 缺少 AI 命令。帮助：sona ai task --help",
        "cli.help.ai.description": "实验性结构化开发者智能任务",
        "cli.help.ai.task": "运行先预览的开发者任务",
        "cli.help.ai.taskType": "要执行的任务类型",
        "cli.help.ai.instruction": "任务指令",
        "cli.help.ai.file": "目标文件路径（可重复指定）",
        "cli.help.ai.provider": "AI 提供方标识符",
        "ai.providerFailure": "所选 AI 提供方请求失败；请检查配置。敏感详情已隐藏。",
        "ai.advancedHelperUnavailable": "此高级 AI 辅助功能在此版本中不可用；未执行任何操作。",
        "cli.ai.requestFailure": "无法读取或验证 AI 任务请求。请检查请求文件或 JSON；敏感详情已隐藏。",
        "cli.ai.task.receiptPath": "回执：{path}",
        "cli.help.ai.model": "AI 模型标识符",
        "cli.help.ai.request": "从路径或 stdin 的 '-' 读取 schema-1 请求",
        "cli.help.ai.format": "输出格式",
        "cli.help.ai.noReceipt": "不写入本地任务回执",
        "cli.help.command.workflow": "检查持久化工作流状态，但不恢复工作",
        "cli.help.command.service": "检查当前进程的受监管服务能力",
        "cli.help.command.runtime": "检查模型、工作流、服务和信任状态",
        "cli.help.command.govern": "验证并解释治理策略",
        "cli.help.command.ai-mode": "启用或检查本地 AI 模式功能",
        "cli.help.command.probe": "运行轻量安全/策略探测或检查标准库",
        "cli.help.command.guard": "Guardian 项目韧性命令",
        "cli.help.guard.operations": "Guardian 操作",
        "cli.help.guard.projectRoot": "要保护的项目根目录（默认为当前目录）",
        "cli.help.guard.init": "为项目根目录初始化 Guardian",
        "cli.help.guard.status": "显示 Guardian 状态",
        "cli.help.guard.verify": "检测与可信基线之间的偏差",
        "cli.help.guard.check": "只读 Guardian 验证的兼容别名",
        "cli.help.guard.explain": "说明 Guardian 工作流状态和后续步骤",
        "cli.help.guard.doctor": "显示 Guardian 就绪情况和策略状态",
        "cli.help.guard.diff": "显示简要偏差详情",
        "cli.help.guard.graph": "显示 Guardian PARG 依赖图",
        "cli.help.guard.audit": "显示本地 Guardian 审计历史",
        "cli.help.guard.verify.runValidation": "运行 init 时记录的可信验证命令",
        "cli.help.guard.audit.limit": "要显示的审计记录上限",
        "cli.help.guard.snapshot": "创建 Guardian 快照",
        "cli.help.guard.snapshot.name": "可选的快照标签",
        "cli.help.guard.quarantine": "将可疑文件复制到本地隔离区",
        "cli.help.guard.quarantine.paths": "要隔离的可选相对路径",
        "cli.help.guard.quarantine.reason": "隔离原因",
        "cli.help.guard.rollback": "恢复最近一次确认正常的快照",
        "cli.help.guard.rollback.snapshotId": "要恢复的快照 ID",
        "cli.help.guard.rollback.dryRun": "预览回滚（默认）",
        "cli.help.guard.rollback.apply": "应用已批准的回滚计划",
        "cli.help.guard.rollback.approve": "批准此次回滚",
        "cli.help.guard.heal": "建议或应用 Guardian 恢复操作",
        "cli.help.guard.heal.apply": "隔离可疑状态并恢复最近一次确认正常的快照",
        "cli.help.guard.heal.approve": "批准此次修复",
        "cli.help.guard.repair": "Guardian 修复的兼容名称",
        "cli.help.guard.repair.apply": "应用已批准的修复计划",
        "cli.help.guard.repair.approve": "批准此次修复",
        "cli.help.guard.report": "输出 Guardian 报告",
        "cli.help.guard.report.json": "输出 JSON 报告",
        "cli.help.guard.proof": "验证、证明并审查 Proof Mode 收据",
        "cli.help.guard.proof.operations": "Proof Mode 操作",
        "cli.help.guard.proof.verify": "验证绑定到 Guardian 的 Proof Mode 收据",
        "cli.help.guard.proof.attest": "记录验证成功且绑定到 Guardian 的 Proof Mode 收据",
        "cli.help.guard.proof.receipt": "Proof Mode 收据路径",
        "cli.help.guard.proof.review": "基于已验证的 Proof 事实运行受治理的建议分析",
        "cli.help.guard.proof.provider": "受治理的提供方 ID，例如 ollama 或 deterministic",
        "cli.help.guard.proof.model": "可选的已注册模型 ID",
        "cli.help.guard.proof.allowNetwork": "明确允许已配置的远程提供方；本地 Ollama 无需此选项",
        "cli.help.guard.proof.history": "显示 Proof Mode 证明记录",
        "cli.help.guard.proof.limit": "要显示的证明记录上限",
        "cli.help.probe.target": "探测目标（stdlib、accessibility 或 guardian）",
        "cli.help.probe.category": "按清单类别筛选 stdlib 输出",
        "cli.help.probe.stability": "按稳定性分组筛选 stdlib 输出",
        "cli.help.probe.profile": "按配置档案筛选无障碍探测输出",
        "cli.help.probe.text": "可选的内联待扫描文本",
        "cli.probe.stdlibFailure": "[ERROR] 标准库探测无法安全完成。",
        "cli.probe.accessibilityFailure": "[ERROR] 无障碍探测无法安全完成。",
        "cli.probe.guardianFailure": "[ERROR] Guardian 探测无法安全完成。",
        "cli.probe.policyFailure": "[ERROR] 策略探测无法安全完成。",
        "cli.help.command.build-info": "显示功能标志与子系统状态",
        "cli.help.command.perf-log": "发出性能事件（需要 SONA_PERF_LOGS=1）",
        "cli.help.proof.description": (
            "使用 Native Core 生成包含隐私保护型执行证据的回执，或验证和检查现有回执。"
            "生成过程不会回退到 Python。"
        ),
        "cli.help.proof.generation": "生成：",
        "cli.help.proof.allowFsRead": "允许文件系统读取",
        "cli.help.proof.allowFsWrite": "允许文件系统写入",
        "cli.help.proof.allowNetwork": "按策略允许网络访问",
        "cli.help.proof.guardianRoot": "绑定已初始化的 Guardian 项目",
        "cli.help.proof.summary": "显示易读的结果摘要",
        "cli.help.proof.limitations": (
            "回执不会被覆盖。schema-1 自哈希可检查完整性和一致性，但不能认证"
            "作者、运行主机或签名者。"
        ),
        "cli.help.proof.diff": "比较两份已验证的回执，不运行程序",
        "multiverse.help": "SIMULATED: 使用本地 Native 运行器比较三个虚拟世界",
        "multiverse.source": "本地 .sona 源文件",
        "multiverse.scenario": "内置场景：save-game",
        "multiverse.scope": "仅使用虚拟文件。这不是执行证明。",
        "multiverse.summary": "{profile}  |  {status}  |  写入：{grant}  |  stdout: {size} B",
        "multiverse.completed": "已完成",
        "multiverse.write_denied": "写入被拒绝",
        "multiverse.storage_full": "写入失败（空间已满）",
        "multiverse.program_error": "程序出错",
        "multiverse.granted": "已授权",
        "multiverse.denied": "已拒绝",
        "multiverse.same": "事件与 normal 相同。",
        "multiverse.first": "首次差异在事件 {index}：{before} → {after}",
        "multiverse.end": "跟踪结束",
        "multiverse.runner_unavailable": "请用 SONA_NATIVE_BINARY 指定含模拟器的匹配版本 Native。",
        "multiverse.invalid_source": "请检查本地 .sona 文件是否有更改、语法错误或读取问题。",
        "multiverse.invalid_scenario": "请使用 --scenario save-game。",
        "multiverse.unsupported": "此模拟不支持该操作或导入。",
        "multiverse.limit_exceeded": "超出模拟限制。请尝试更小的程序。",
        "multiverse.cancelled": "模拟已取消。",
        "multiverse.internal_error": "模拟失败，无法比较。",
        "cli.help.proof.diffExit": "记录的行为有变化时返回退出码 3",
        "proof.diff.error": "PROOF-DIFF-001: 比较失败，未生成结果。",
        "proof.diff.invalid": "已拒绝回执 {side}：{id} [{code}]",
        "proof.diff.title": "Sona Proof Diff · 回执比较",
        "proof.diff.before": "之前",
        "proof.diff.after": "之后",
        "proof.diff.streams": "输出变化：{streams}",
        "proof.diff.sameOutput": "stdout 和 stderr 的摘要及大小均相同。",
        "proof.diff.grants": "权限变化",
        "proof.diff.off": "拒绝",
        "proof.diff.on": "授予",
        "proof.diff.first": "首个不同的效果：{index}",
        "proof.diff.order": "仅效果的顺序发生了变化。",
        "proof.diff.unknown": "未分类的操作发生了变化；标签已隐藏。",
        "proof.diff.context": "上下文变化：{fields}",
        "proof.diff.changed": "记录的行为发生了变化。",
        "proof.diff.same": "比较的观测结果无变化。",
        "proof.diff.limits": "仅比较已记录的效果。无法比较目标。未检查 Guardian 信任状态。",
        "proof.diff.coverage": "覆盖范围有限：{flags}",
        "cli.help.proof.verify": "验证回执结构、规范字节和自哈希",
        "cli.help.proof.inspect": "先验证，再显示记录的运行时和效果信息",
        "cli.help.proof.receiptArg": "Proof Mode 回执路径",
        "cli.help.proof.jsonArg": "打印机器可读 JSON",
        "cli.help.guardian.description": (
            "Guardian 管理本地能力策略和经过审查的基线。先运行 init，然后在执行绑定 Guardian 的 "
            "Proof Mode 工作流前使用 check 和 explain。"
        ),
        "cli.help.guardian.formatArg": "输出格式；auto 在终端中使用文本，重定向时使用 JSON",
        "cli.help.guardian.beginner": "入门步骤：",
        "cli.help.guardian.readOnly": (
            "check 和 explain 为只读操作。更改项目状态的命令必须使用其文档说明的应用和审批控制。"
        ),
        "cli.help.guardian.init": "创建策略、可信基线、快照和本地审计状态",
        "cli.help.guardian.status": "显示初始化和断路器状态",
        "cli.help.guardian.verify": "将当前项目状态与可信基线进行比较",
        "cli.help.guardian.check": "只读检查策略、基线、偏移和 Proof Mode 的就绪状态",
        "cli.help.guardian.explain": "解释能力决策、警告和下一项安全操作",
        "cli.help.guardian.diff": "简要显示与可信基线的差异",
        "cli.help.guardian.doctor": "诊断 Guardian 配置和就绪状态",
        "cli.help.guardian.graph": "生成项目关系图",
        "cli.help.guardian.audit": "读取最近的 Guardian 审计记录",
        "cli.help.guardian.heal": "预览或应用受治理的隔离与恢复流程",
        "cli.help.guardian.repair": "受治理恢复工作流的兼容名称",
        "cli.help.guardian.rollback": "预览或恢复选定的可信快照",
        "cli.help.guardian.history": "读取最近的 Guardian 审计历史",
        "cli.help.guardian.snapshot": "创建新的项目快照",
        "cli.help.guardian.quarantine": "将选定的可疑文件复制到本地隔离区",
        "cli.help.guardian.report": "输出 Guardian 项目报告",
        "cli.help.guardian.proof": "验证、证明并审查 Proof Mode 回执",
        "cli.help.guardian.proof.verify": "验证绑定 Guardian 的 Proof Mode 回执",
        "cli.help.guardian.proof.attest": "记录成功的 Guardian 绑定 Proof Mode 回执",
        "cli.help.guardian.proof.review": "对已验证的 Proof 信息运行受治理的建议分析",
        "cli.help.guardian.proof.history": "显示 Guardian Proof Mode 历史",
        "cli.help.guardian.proof.projectRootArg": "Guardian 项目根目录",
        "cli.help.guardian.proof.receiptArg": "Proof Mode 回执路径",
        "cli.help.guardian.proof.providerArg": "受治理的提供方标识",
        "cli.help.guardian.proof.modelArg": "可选的已注册模型标识",
        "cli.help.guardian.proof.allowNetworkArg": (
            "明确允许已配置的远程提供方；本地 Ollama 无需此选项"
        ),
        "cli.help.guardian.proof.limitArg": "要显示的证明记录数上限",
        "cli.help.aiModel.description": "管理用于离线 AI 的本地 Ollama 模型",
        "cli.help.aiMode.action": "查看、启用或停用缓存/熔断器辅助功能",
        "cli.help.aiMode.model": "启用时要检查的模型（默认：{model}）",
        "cli.help.aiMode.persist": (
            "将缓存/熔断器偏好设置保存到 ~/.sona/ai-mode.json"
        ),
        "cli.help.aiModel.operations": "AI 模型操作",
        "cli.help.aiModel.status": "检查所需模型是否已安装",
        "cli.help.aiModel.pull": "通过 Ollama 下载所需模型",
        "cli.help.aiModel.inspectArg": "要检查的模型名称（默认：{model}）",
        "cli.help.aiModel.downloadArg": "要下载的模型名称（默认：{model}）",
        "cli.help.model.description": "管理本地 GGUF 模型和 AI 提供方描述",
        "cli.help.model.list": "列出本地 GGUF 模型和提供方描述",
        "cli.help.model.add": "注册本地 GGUF 模型文件",
        "cli.help.model.inspect": "不加载模型而检查元数据和本地运行环境",
        "cli.help.model.remove": "从注册表移除模型但不删除文件",
        "cli.help.model.default": "设置默认的本地 GGUF 模型",
        "cli.help.model.register": "注册 schema-1 模型清单",
        "cli.help.model.test": "验证模型配置",
        "cli.help.model.health": "显示模型注册表状态",
        "cli.help.model.pathArg": "现有 GGUF 模型文件的路径",
        "cli.help.model.idArg": "稳定的模型标识",
        "cli.help.model.addId": "稳定的模型标识（默认使用规范化后的文件名）",
        "cli.help.model.contextArg": "声明的上下文令牌上限（默认：4096）",
        "cli.help.model.setDefaultArg": "注册后将此模型设为默认模型",
        "cli.help.model.verifyHashArg": "检查本地模型时计算文件哈希",
        "cli.help.model.deviceArg": "设备选择（auto、cpu 或 cuda）",
        "cli.help.model.architectureArg": "模型架构标签",
        "cli.help.model.quantizationArg": "模型量化标签",
        "cli.help.model.manifestArg": "schema-1 模型清单路径",
        "cli.help.model.scopeArg": "注册范围（workspace 或 user）",
        "cli.model.list.empty": "尚未注册本地 GGUF 模型。",
        "cli.model.list.default": "（默认）",
        "cli.model.list.providers": "已注册的 AI 提供方描述：{count} 个",
        "cli.model.inspect.title": "Sona 模型检查",
        "cli.model.inspect.model": "模型：{value}",
        "cli.model.inspect.name": "名称：{value}",
        "cli.model.inspect.format": "格式：GGUF v{version}",
        "cli.model.inspect.size": "大小：{value}",
        "cli.model.inspect.architecture": "架构：{value}",
        "cli.model.inspect.quantization": "量化：{value}",
        "cli.model.inspect.contextDeclared": "上下文：已配置 {configured} 个令牌；声明 {declared} 个令牌",
        "cli.model.inspect.contextUnknown": "上下文：已配置 {configured} 个令牌；模型上限未知",
        "cli.model.inspect.runtime": "运行时：{value}",
        "cli.model.inspect.device": "设备：{value}（有效设备：{effective}）",
        "cli.model.inspect.gpuOffload": "GPU 卸载：{value}",
        "cli.model.inspect.cpu": "CPU：{model}（{count} 个逻辑核心）",
        "cli.model.inspect.ram": "物理内存：{value}",
        "cli.model.inspect.accelerator": "加速器：{value}",
        "cli.model.inspect.integrity": "完整性：{value}",
        "cli.model.inspect.preflight": "预检：{value}",
        "cli.model.inspect.note": (
            "注意：预检仅检查文件元数据和声明的设备选项；不能证明模型加载成功、"
            "内存可用、架构受支持或性能表现。"
        ),
        "cli.model.value.unknown": "未知",
        "cli.model.runtime.version": "llama.cpp {version}",
        "cli.model.runtime.unavailable": "llama.cpp 不可用",
        "cli.model.gpuOffload.available": "构建中可用",
        "cli.model.gpuOffload.notCompiled": "未编译",
        "cli.model.accelerator.notDetected": "未检测到",
        "cli.model.integrity.verified": "已验证",
        "cli.model.integrity.mismatch": "不匹配",
        "cli.model.integrity.notRecomputed": "已记录，未重新计算",
        "cli.model.integrity.noHash": "未记录哈希",
        "cli.model.preflight.passed": "预检通过",
        "cli.model.preflight.runtimeUnavailable": "运行时不可用",
        "cli.model.preflight.blocked": "已阻止",
        "cli.model.preflight.blockerItem": "  - {detail}",
        "cli.model.preflight.warningItem": "  ! {detail}",
        "cli.model.preflight.metadataUnavailable": "没有可用的有效 GGUF 元数据。",
        "cli.model.preflight.noTensors": "GGUF 文件不包含模型张量。",
        "cli.model.preflight.architectureMismatch": "注册的架构与 GGUF 元数据不匹配。",
        "cli.model.preflight.contextExceeded": "已配置的上下文超过 GGUF 声明的架构上下文上限。",
        "cli.model.preflight.cudaUnavailable": "已选择 CUDA，但此 llama.cpp 构建不支持 GPU 卸载。",
        "cli.model.preflight.nvidiaUnavailable": "已选择 CUDA，但未检测到 NVIDIA GPU。",
        "cli.model.preflight.ramWarning": "模型文件大于检测到的物理内存；可能发生换页或加载失败。",
        "cli.model.preflight.vramWarning": "模型文件大于首个检测到的 GPU 显存；可能无法完全卸载到显卡。",
        "cli.usage.error": "SonaUsageError: {detail}",
        "cli.usage.invalidChoice": (
            "参数 {argument}：无效选项 {value}（可选项：{choices}）"
        ),
        "cli.usage.requiredArguments": "缺少必需参数：{arguments}",
        "cli.usage.unrecognizedArguments": "无法识别的参数：{arguments}",
        "spm.error.prefix": "错误",
        "spm.error.genericFailure": "无法安全完成软件包命令。",
        "spm.error.stateFileMissing": "软件包状态文件缺失或不是普通文件。",
        "spm.error.catalogManifestUnavailable": "标准库 MANIFEST.json 不可用。",
        "spm.error.catalogManifestUnreadable": "无法安全读取标准库 MANIFEST.json。",
        "spm.error.catalogOutputWriteFailed": "无法写入目录。",
        "spm.error.manifestSchema": "清单必须声明 spm.schema {schema}。",
        "spm.error.manifestObjectField": "清单字段 '{field}' 必须是对象。",
        "spm.error.manifestDependencyName": "依赖项名称必须是以点分隔的 Sona 标识符。",
        "spm.error.manifestDependencyRecord": "依赖项 '{name}' 必须使用本地路径记录。",
        "spm.error.manifestDependencyPath": "依赖项 '{name}' 需要非空本地路径。",
        "spm.error.manifestDependencyVersion": "依赖项 '{name}' 的版本值无效。",
        "spm.error.manifestDependencyIntegrity": "依赖项 '{name}' 的完整性值无效。",
        "spm.error.manifestDuplicateDependency": "依赖项 '{name}' 被重复声明。",
        "spm.error.manifestAlreadyDeclared": "依赖项 '{name}' 已在 {group} 中声明。",
        "spm.error.stateFileInvalidJson": "{label} 不是有效的 UTF-8 JSON。",
        "spm.error.stateFileNotObject": "{label} 必须包含 JSON 对象。",
        "spm.error.declaredIntegrityMismatch": "依赖项 '{name}' 与声明的完整性值不匹配。",
        "spm.error.stagedIntegrityMismatch": "依赖项 '{name}' 未通过暂存验证。",
        "spm.error.lockSchemaUnsupported": "不支持此锁文件架构。",
        "spm.error.lockAlgorithmUnsupported": "不支持此锁文件完整性算法。",
        "spm.error.lockPackagesNotObject": "锁文件的 packages 字段必须是对象。",
        "spm.error.lockIncludeDevInvalid": "schema-2 锁文件的 includeDev 值无效。",
        "spm.error.lockEntryNotObject": "锁条目 '{name}' 必须是对象。",
        "spm.error.lockEntryIncomplete": "锁条目 '{name}' 不完整。",
        "spm.error.lockEntryIntegrityInvalid": "锁条目 '{name}' 的完整性值无效。",
        "spm.error.lockEntrySourceMetadataInvalid": "锁条目 '{name}' 的来源元数据无效。",
        "spm.error.projectRootInvalid": "项目根目录必须是已存在的目录。",
        "spm.error.modulesDirectoryInvalid": "spm.modulesDir 必须是项目内安全的相对路径，且不能与元数据重叠。",
        "spm.error.pathBoundaryViolation": "路径超出了项目或软件包允许的边界。",
        "spm.error.symlinkPathForbidden": "SPM 不允许使用经过符号链接的路径。",
        "spm.error.dependencySourceUnavailable": "本地依赖源不可用或无法安全检查。",
        "spm.error.dependencySourceOverlap": "依赖源不能与项目或安装目标重叠。",
        "spm.error.dependencyTreeEntryUnsupported": "依赖树包含非普通文件或目录的条目。",
        "spm.error.installStagingFailed": "安装暂存失败；活动状态未更改。",
        "spm.error.installCommitRolledBack": "安装提交失败；已恢复先前状态。",
        "spm.error.installRecoveryIncomplete": "安装提交失败，自动恢复尚未完成。",
        "spm.error.metadataWriteFailed": "无法以原子方式写入软件包元数据。",
        "spm.error.installTargetsOverlap": (
            "依赖项 '{left}' 和 '{right}' 的安装目标重叠。"
        ),
        "spm.init.completed": "清单已初始化：{path}",
        "spm.list.empty": "没有依赖项",
        "spm.add.kind.dependency": "依赖项",
        "spm.add.kind.devDependency": "开发依赖项",
        "spm.add.completed": "已添加{kind}：'{name}' -> {path}",
        "spm.install.item": "已安装：{name}",
        "spm.install.modulesDir": "模块目录：{path}",
        "spm.lock.summary": "锁文件：schema-{schema}（{algorithm}）",
        "spm.list.item": "{name} -> {path}",
        "spm.lock.completed": "已将 {count} 个软件包按 {algorithm} 锁定到 {filename}",
        "spm.verify.count": "已验证：{count} 项通过",
        "spm.verify.missingHeading": "缺失项（{count}）：",
        "spm.verify.integrityHeading": "完整性不匹配（{count}）：",
        "spm.verify.integrityItem": "  - {name}：预期 {expected}...，实际 {actual}...",
        "spm.verify.manifestHeading": "清单不匹配（{count}）：",
        "spm.verify.success": "所有软件包均已验证。",
        "spm.catalog.written": "目录已写入：{path}",
        "spm.catalog.title": "Sona 标准库 v{version}",
        "spm.catalog.moduleCount": "模块总数：{count}",
        "spm.catalog.categories": "类别：{categories}",
        "spm.catalog.modulesHeading": "模块：",
        "spm.catalog.moduleItem": "  [{category}] {name}{suffix}",
        "cli.usage.hint": "  提示：运行 'sona --help' 查看可用命令。",
        "cli.check.fileNotFound": "未找到文件\uFF1A{file}",
        "cli.check.notRegularFile": "检查目标不是普通文件\uFF1A{file}",
        "cli.check.notRegularFileHint": "  提示\uFF1A请传入 .sona 或 .smod 文件路径。",
        "cli.check.pathHint": "  提示\uFF1A检查路径后重试。",
        "cli.check.syntaxPassed": "[OK] {file} 语法检查通过",
        "cli.check.syntaxFailed": "[ERROR] {file} 语法检查失败",
        "cli.check.parserUnavailable": "[ERROR] 无法加载源代码或规范解析器。",
        "cli.check.internalFailure": "[ERROR] 语法检查遇到内部错误。",
        "cli.check.warnings": "[WARN] 警告\uFF1A",
        "cli.check.suggestions": "[HINT] 建议\uFF1A",
        "cli.format.fileNotFound": "[ERROR] 找不到文件\uFF1A{file}",
        "cli.format.alreadyFormatted": "[OK] 已符合格式\uFF1A{file}",
        "cli.format.formatted": "[OK] 已格式化\uFF1A{file}",
        "cli.format.failed": "[ERROR] 格式化错误\uFF1A{error}",
        "cli.error.detailsWithheld": "出于安全考虑，已省略错误详情。",
        "cli.transpile.fileNotFound": "[ERROR] 找不到文件\uFF1A{file}",
        "cli.transpile.failedHeading": "[ERROR] 转译失败\uFF1A",
        "cli.transpile.warningsHeading": "[WARN] 转译警告\uFF1A",
        "cli.transpile.completed": "[OK] 已转译 {source} 到 {output}",
        "cli.transpile.failed": "[ERROR] 转译错误\uFF1A{error}",
        "cli.doctor.title": "[DOCTOR] Sona Doctor - 系统健康检查",
        "cli.doctor.stdlibRoot": "[OK] Stdlib 根目录\uFF1A{path}",
        "cli.doctor.stdlibModules": (
            "[OK] 模块数\uFF1A{mods} (原生 {native}, 嵌套 {nested}, "
            "用户 {user})"
        ),
        "cli.doctor.stdlibDiscovery": "[OK] Stdlib 发现\uFF1A静态清单元数据",
        "cli.doctor.stdlibUnavailable": (
            "[WARN] Stdlib\uFF1A健康检查不可用；已省略详细信息。"
        ),
        "cli.doctor.details": "[INFO] 详细诊断\uFF1A",
        "cli.doctor.modelReadiness": "[AI] 离线模型就绪状态\uFF1A",
        "cli.doctor.model": "模型 {model} 可在 {host} 上使用",
        "cli.doctor.status": "状态\uFF1A{status}",
        "cli.doctor.hint": "提示\uFF1A{detail}",
        "cli.doctor.state.notRunning": "未运行",
        "cli.doctor.state.missing": "缺少模型",
        "cli.doctor.state.error": "错误",
        "cli.doctor.state.unknown": "未知",
        "cli.doctor.localAiDetailsWithheld": "已隐藏本地 AI 诊断详情。",
        "cli.doctor.runtimeFeatures": "[AI] 运行时功能\uFF1A",
        "cli.doctor.cacheEnabled": "缓存已启用\uFF1A{enabled}",
        "cli.doctor.breakerEnabled": "熔断器已启用\uFF1A{enabled}",
        "cli.doctor.enableHint": (
            "提示\uFF1A模型就绪后，运行 'sona ai-mode enable --persist' "
            "可同时启用两项功能。"
        ),
        "cli.doctor.disableHint": (
            "提示\uFF1A需要时运行 'sona ai-mode disable' 即可恢复。"
        ),
        "cli.doctor.persistedDefaults": (
            "持久化默认值\uFF08{path}\uFF09\uFF1A缓存={cache}\uFF0C"
            "熔断器={breaker}"
        ),
        "cli.doctor.persistedDefaultsUnset": (
            "持久化默认值\uFF1A未设置\uFF08目标 {path}\uFF09"
        ),
        "cli.aiMode.modelStatus": "[AI] 模型状态\uFF1A{status}",
        "cli.aiMode.status.ready": "就绪",
        "cli.aiMode.status.notRunning": "未运行",
        "cli.aiMode.status.missing": "缺少模型",
        "cli.aiMode.status.error": "错误",
        "cli.aiMode.status.unknown": "未知",
        "cli.aiModel.host": "[AI] Ollama 主机\uFF1A{host}",
        "cli.aiModel.ollamaUnavailable": (
            "[WARN] Ollama 尚未运行。请从 {url} 安装或启动。"
        ),
        "cli.aiModel.detail": "       详情\uFF1A{detail}",
        "cli.ollama.detailsWithheld": "出于安全考虑，已隐藏 Ollama 诊断详情。",
        "cli.aiModel.ready": "[OK] 模型 '{model}' 已可用于离线模式。",
        "cli.aiModel.downloaded": "[OK] 模型 '{model}' 已成功下载。",
        "cli.aiModel.error": "[ERROR] 模型检查失败\uFF1A{detail}",
        "cli.aiModel.missing": (
            "[WARN] 缺少模型 '{model}'。运行 '{command}' 进行下载（约 4 GB）。"
        ),
        "cli.aiMode.helpersUnavailable": "[ERROR] 本地 AI 工具不可用。",
        "cli.aiMode.resolveHint": "      请先解决上述问题，再重新运行 'sona ai-mode enable'。",
        "cli.aiMode.modelSkipped": "[AI] 模型状态\uFF1A已跳过（disable 无需检查本地模型）",
        "cli.aiMode.persistIgnored": "[WARN] 'status' 操作忽略 --persist。",
        "cli.aiMode.cacheEnabled": "[AI] 缓存已启用\uFF1A{enabled}",
        "cli.aiMode.breakerEnabled": "[AI] 熔断器已启用\uFF1A{enabled}",
        "cli.aiMode.persistedUnset": "[AI] 持久化默认值\uFF1A未设置（使用 --persist 保存）",
        "cli.aiMode.targetFile": "      目标文件\uFF1A{path}",
        "cli.aiMode.persisted": (
            "[AI] 持久化默认值（{path}）\uFF1A缓存={cache}，熔断器={breaker}"
        ),
        "cli.aiMode.sessionCleared": "[AI] 已从此进程清除 {keys}。",
        "cli.aiMode.sessionEmpty": "[AI] 当前没有活动的会话环境覆盖项。",
        "cli.aiMode.storedBothOff": "[OK] 已保存持久化默认值：{path}（缓存/熔断器均已关闭）。",
        "cli.aiMode.storeFailed": "[WARN] 无法保存本地 AI 默认值；已省略异常详情。",
        "cli.aiMode.disablePersistenceFailed": "[WARN] 已清除会话覆盖项；持久化默认值未更改。",
        "cli.aiMode.removed": "[OK] 已移除持久化默认值\uFF1A{path}",
        "cli.aiMode.noPersisted": "[AI] 未设置持久化默认值。",
        "cli.aiMode.removeWindows": "[HINT] 从当前 shell 中删除以下变量：",
        "cli.aiMode.removePosix": "[HINT] 使用以下命令删除环境变量：",
        "cli.aiMode.reverted": "[OK] 本地 AI 模式默认值已恢复。如有需要，请重启 shell/editor。",
        "cli.aiMode.enableWindows": "[HINT] 在 PowerShell 中运行以下命令以永久启用缓存和熔断器：",
        "cli.aiMode.enablePosix": "[HINT] 在 shell 中运行以下命令以启用缓存和熔断器：",
        "cli.aiMode.stored": "[OK] 已保存持久化默认值：{path}",
        "cli.aiMode.verified": "[OK] 本地 AI 模式依赖项已验证。如有需要，请重启 shell/editor。",
        "cli.doctor.sessionOverrides": "会话覆盖项\uFF1A",
        "cli.doctor.unset": "未设置",
        "cli.doctor.on": "开",
        "cli.doctor.off": "关",
        "guardian.state": "状态",
        "guardian.baseline": "可信基线",
        "guardian.proofMode": "Proof 模式",
        "guardian.policy": "策略",
        "guardian.capabilities": "能力",
        "guardian.warnings": "警告",
        "guardian.next": "下一步",
        "proof.titleVerification": "Proof 模式验证",
        "proof.titleInspection": "Proof 模式检查",
        "proof.receipt": "回执",
        "proof.integrity": "完整性",
        "proof.execution": "执行",
        "proof.program": "程序",
        "proof.runtime": "运行时",
        "proof.engine": "引擎",
        "proof.pythonInvolved": "已参与",
        "proof.pythonNotInvolved": "未参与记录的执行",
        "proof.fallback": "回退",
        "proof.guardian": "Guardian",
        "proof.schema": "架构版本",
        "proof.runtimeIdentity": "运行时标识",
        "proof.nativeBinary": "原生二进制",
        "proof.sourceRevision": "源代码修订版本",
        "proof.nativeNotRecorded": "此生成器未记录原生二进制",
        "proof.revisionNotRecorded": "此生成器未记录源代码修订版本",
        "proof.diagnostic": "诊断",
        "proof.message": "消息",
        "proof.capabilities": "能力",
        "proof.observedEffects": "观测到的效果",
        "proof.none": "无",
        "proof.programIdentity": "程序标识",
        "proof.source": "源代码",
        "proof.container": "容器",
        "proof.outputIdentity": "输出标识",
        "proof.stdout": "标准输出",
        "proof.stderr": "标准错误输出",
        "proof.receiptIdentity": "回执标识",
        "proof.generated": "生成时间",
        "proof.hash": "哈希",
        "proof.sourceBackedBytecode": "源代码支持的字节码",
    },
}


def normalize_locale(value: str | None) -> str | None:
    """Map supported locale tags and common OS variants to catalog IDs."""
    if not isinstance(value, str):
        return None
    candidate = value.strip().replace("_", "-")
    if not candidate:
        return None
    lowered = candidate.casefold()
    language = lowered.split("-", 1)[0]
    if language == "english":
        return "en"
    if language == "spanish":
        return "es"
    if language == "japanese":
        return "ja"
    if language in {"chinese", "chinese (simplified)", "chinese (traditional)"}:
        if "traditional" in language or any(
            region in lowered for region in ("-taiwan", "-hong kong", "-macau")
        ):
            return None
        if "simplified" in language or "-china" in lowered or "-singapore" in lowered:
            return "zh-CN"
    if language == "en":
        return "en"
    if language == "es":
        return "es"
    if language == "ja":
        return "ja"
    if language == "zh" and ("-cn" in lowered or "-hans" in lowered or lowered == "zh"):
        return "zh-CN"
    return None


def resolve_locale(
    *,
    explicit: str | None = None,
    environment: str | None = None,
    user_config: str | None = None,
    os_locale: str | None = None,
) -> str:
    """Resolve CLI locale by contract; an invalid selected value falls to English."""
    selected = next(
        (value for value in (explicit, environment, user_config, os_locale) if value is not None),
        None,
    )
    return normalize_locale(selected) or "en"


def _read_user_locale() -> str | None:
    configured_home = os.environ.get("SONA_HOME")
    home = Path(configured_home).expanduser() if configured_home else Path.home() / ".sona"
    config_path = home / "config.json"
    try:
        payload: Any = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    value = payload.get("locale") if isinstance(payload, dict) else None
    return value if isinstance(value, str) else None


def _read_os_locale() -> str | None:
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name)
        if value:
            return value.split(".", 1)[0].split("@", 1)[0]
    try:
        current = system_locale.getlocale()[0]
    except (ValueError, TypeError):
        return None
    return current


def get_cli_locale(explicit: str | None = None) -> str:
    """Resolve CLI locale using --locale > SONA_LOCALE > user config > OS > en."""
    return resolve_locale(
        explicit=explicit,
        environment=os.environ.get("SONA_LOCALE"),
        user_config=_read_user_locale(),
        os_locale=_read_os_locale(),
    )


def set_active_locale(value: str) -> None:
    """Set the locale for human-facing messages in the current execution context."""
    _active_locale.set(normalize_locale(value) or "en")


def active_locale() -> str:
    return _active_locale.get()


def terminal_width(value: str) -> int:
    """Return terminal-cell width for ordinary localized labels."""
    return sum(
        0
        if unicodedata.combining(character)
        else 2
        if unicodedata.east_asian_width(character) in {"W", "F"}
        else 1
        for character in value
    )


def pad_terminal_label(value: str, width: int = 15) -> str:
    """Pad a report label to a display-cell width, with one separator minimum."""
    return value + " " * max(1, width - terminal_width(value))


def message(key: str, fallback: str, **values: Any) -> str:
    """Format one semantic, human-facing message; machine output bypasses this."""
    template = _MESSAGES.get(active_locale(), {}).get(key, fallback)
    try:
        required_fields = {
            field_name
            for _, field_name, _, _ in Formatter().parse(template)
            if field_name is not None
        }
        if set(values) - required_fields:
            template = fallback
        return template.format(**values)
    except (KeyError, ValueError):
        # A broken translation must not break the underlying CLI operation.
        return fallback.format(**values)
