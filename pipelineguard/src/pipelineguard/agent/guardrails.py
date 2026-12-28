
import re


DEFAULT_MAX_INPUT_LENGTH = 10_000
DEFAULT_MAX_OUTPUT_LENGTH = 20_000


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

    if not isinstance(query, str):
        raise ValueError("User input must be a string.")

    cleaned_query = query.strip()

    if not cleaned_query:
        raise ValueError("User input cannot be empty.")

    if not isinstance(max_length, int) or isinstance(max_length, bool):
        raise ValueError("Maximum input length must be an integer.")

    if max_length <= 0:
        raise ValueError("Maximum input length must be positive.")

    if len(cleaned_query) > max_length:
        raise ValueError("User input exceeds the maximum allowed length.")

    # Permit normal whitespace, but reject other control characters.
    if any(
        ord(character) < 32 and character not in "\n\r\t"
        for character in cleaned_query
    ):
        raise ValueError("User input contains invalid control characters.")

    # Reject input containing potentially exposed credentials.
    if detect_sensitive_data(cleaned_query):
        raise ValueError(
            "User input contains potentially sensitive credentials."
        )

    return cleaned_query


def detect_prompt_injection(text: str) -> bool:
    """
    Detect common prompt-injection instruction patterns.

    This is a heuristic check, not a complete security mechanism.
    It flags suspicious text but does not automatically reject it.
    """

    if not isinstance(text, str):
        raise ValueError("Input must be a string.")

    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return True

    return False


def detect_sensitive_data(text: str) -> bool:
    """
    Detect common credential patterns in text.

    This check is not guaranteed to identify every secret format.
    """

    if not isinstance(text, str):
        raise ValueError("Input must be a string.")

    for pattern in SENSITIVE_DATA_PATTERNS:
        if re.search(pattern, text):
            return True

    return False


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

    if not isinstance(output, str):
        raise ValueError("Assistant output must be a string.")

    cleaned_output = output.strip()

    if not cleaned_output:
        raise ValueError("Assistant output cannot be empty.")

    if not isinstance(max_length, int) or isinstance(max_length, bool):
        raise ValueError("Maximum output length must be an integer.")

    if max_length <= 0:
        raise ValueError("Maximum output length must be positive.")

    if len(cleaned_output) > max_length:
        raise ValueError(
            "Assistant output exceeds the maximum allowed length."
        )

    if detect_sensitive_data(cleaned_output):
        raise ValueError(
            "Assistant output contains a potentially exposed credential."
        )

    return cleaned_output
