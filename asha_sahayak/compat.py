"""Runtime compatibility shims. Import and call before launching Gradio."""
import logging

logger = logging.getLogger(__name__)

_PATCH_MARKER = "_asha_patched"


def patch_gradio_client() -> None:
    """Make gradio_client tolerate boolean JSON Schemas (crash seen on Python 3.13).

    In JSON Schema, ``true``/``false`` are valid schemas meaning "any value" /
    "no value". gradio_client's type-hint generation assumes every schema is a
    dict and raises on a bool during API-info generation. Both affected
    functions are wrapped to return ``"any"`` for non-dict schemas. Replacing
    the module attributes also fixes the recursive calls, because Python
    resolves global names at call time.

    Safe to call more than once, and a no-op if gradio_client is missing.
    """
    try:
        import gradio_client.utils as gc_utils

        if getattr(gc_utils, _PATCH_MARKER, False):
            return

        original_get_type = gc_utils.get_type
        original_json_schema_to_python_type = gc_utils._json_schema_to_python_type

        def safe_get_type(schema):
            if not isinstance(schema, dict):
                return "any"
            return original_get_type(schema)

        def safe_json_schema_to_python_type(schema, defs=None):
            if not isinstance(schema, dict):
                return "any"
            return original_json_schema_to_python_type(schema, defs)

        gc_utils.get_type = safe_get_type
        gc_utils._json_schema_to_python_type = safe_json_schema_to_python_type
        setattr(gc_utils, _PATCH_MARKER, True)
    except Exception:  # never let a shim stop the app from starting
        logger.warning("Could not patch gradio_client; continuing without it.", exc_info=True)
