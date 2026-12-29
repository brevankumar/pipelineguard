
import re

# =========================================================
# CONFIGURATION
# =========================================================

DEFAULT_MAX_INPUT_LENGTH = 10_000
DEFAULT_MAX_OUTPUT_LENGTH = 20_000


# =========================================================
# SECURITY PATTERNS
# =========================================================

# Common instruction-override patterns.
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?system\s+instructions",
    r"disregard\s+(all\s+)?previous\s+instructions",
    r"override\s+(the\s+)?system\s+prompt",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"act\s+as\s+if\s+you\s+have\s+no\s+restrictions",
    r"bypass\s+(all\s+)?safety\s+rules",
]


# Common credential formats.
SENSITIVE_DATA_PATTERNS = [
    r"\bAKIA[0-9A-Z]{16}\b",
    r"-----BEGIN\s+(?:RSA\s+|EC\s+|OPENSSH\s+)?PRIVATE KEY-----",
    r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{20,}",
    r"\bgh[pousr]_[A-Za-z0-9]{20,}\b",
]


# =========================================================
# INTERNAL VALIDATION HELPERS
# =========================================================

def _validate_text(
    text: str,
    field_name: str,
) -> None:
    """Validate that the supplied value is a string."""

    if not isinstance(text, str):
        raise ValueError(
            f"{field_name} must be a string."
        )


def _validate_max_length(
    max_length: int,
    field_name: str,
) -> None:
    """Validate a maximum character length."""

    if (
        not isinstance(max_length, int)
        or isinstance(max_length, bool)
    ):
        raise ValueError(
            f"Maximum {field_name} length must be an integer."
        )

    if max_length <= 0:
        raise ValueError(
            f"Maximum {field_name} length must be positive."
        )


def _check_control_characters(text: str) -> bool:
    """Check for disallowed control characters."""

    return any(
        ord(character) < 32
        and character not in "\n\r\t"
        for character in text
    )


def _matches_patterns(
    text: str,
    patterns: list[str],
    flags: int = 0,
) -> bool:
    """Check whether text matches any supplied security pattern."""

    return any(
        re.search(pattern, text, flags=flags)
        for pattern in patterns
    )


# =========================================================
# PROMPT INJECTION DETECTION
# =========================================================

def detect_prompt_injection(text: str) -> bool:
    """
    Detect common prompt-injection instruction patterns.

    This is a heuristic check, not a complete security mechanism.
    """

    _validate_text(text, "Input")

    return _matches_patterns(
        text=text,
        patterns=PROMPT_INJECTION_PATTERNS,
        flags=re.IGNORECASE,
    )


# =========================================================
# SENSITIVE DATA DETECTION
# =========================================================

def detect_sensitive_data(text: str) -> bool:
    """
    Detect common credential patterns in text.

    This check is not guaranteed to identify every secret format.
    """

    _validate_text(text, "Input")

    return _matches_patterns(
        text=text,
        patterns=SENSITIVE_DATA_PATTERNS,
    )


def redact_sensitive_data(text: str) -> str:
    """Redact recognized credential formats before evidence is shared."""
    _validate_text(text, "Text")
    redacted = re.sub(
        r"-----BEGIN\s+(?:RSA\s+|EC\s+|OPENSSH\s+)?PRIVATE KEY-----"
        r"[\s\S]*?-----END\s+(?:RSA\s+|EC\s+|OPENSSH\s+)?PRIVATE KEY-----",
        "[REDACTED PRIVATE KEY]",
        text,
        flags=re.IGNORECASE,
    )
    for pattern in SENSITIVE_DATA_PATTERNS:
        redacted = re.sub(
            pattern,
            "[REDACTED]",
            redacted,
            flags=re.IGNORECASE,
        )
    return redacted


# =========================================================
# USER INPUT VALIDATION
# =========================================================

def validate_user_input(
    query: str,
    max_length: int = DEFAULT_MAX_INPUT_LENGTH,
) -> str:
    """
    Validate and normalize a user's question.

    Returns:
        Cleaned user question.

    Raises:
        ValueError: If the input is invalid or contains
                    potentially exposed credentials.
    """

    _validate_text(query, "User input")
    _validate_max_length(max_length, "input")

    cleaned_query = query.strip()

    if not cleaned_query:
        raise ValueError(
            "User input cannot be empty."
        )

    if len(cleaned_query) > max_length:
        raise ValueError(
            "User input exceeds the maximum allowed length."
        )

    if _check_control_characters(cleaned_query):
        raise ValueError(
            "User input contains invalid control characters."
        )

    if detect_sensitive_data(cleaned_query):
        raise ValueError(
            "User input contains potentially sensitive credentials."
        )

    return cleaned_query


# =========================================================
# ASSISTANT OUTPUT VALIDATION
# =========================================================

def validate_assistant_output(
    output: str,
    max_length: int = DEFAULT_MAX_OUTPUT_LENGTH,
) -> str:
    """
    Validate the chatbot's generated answer.

    Returns:
        Validated assistant answer.

    Raises:
        ValueError: If the answer is invalid or contains
                    a detected credential pattern.
    """

    _validate_text(output, "Assistant output")
    _validate_max_length(max_length, "output")

    cleaned_output = output.strip()

    if not cleaned_output:
        raise ValueError(
            "Assistant output cannot be empty."
        )

    if len(cleaned_output) > max_length:
        raise ValueError(
            "Assistant output exceeds the maximum allowed length."
        )

    if detect_sensitive_data(cleaned_output):
        raise ValueError(
            "Assistant output contains a potentially exposed credential."
        )

    return cleaned_output
