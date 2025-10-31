import re
from typing import Tuple

def to_template_and_class(step_type: str, step_statement: str) -> Tuple[str, str]:
    """
    Convert step statement to template and class name format expected by tests.

    This function:
    1. Removes Given/When/Then keywords
    2. Converts quoted strings to 'x'
    3. Converts numbers to 'n'
    4. Creates class name in API_Snake_Case format

    Args:
        step_type: The step type prefix (e.g., "API")
        step_statement: The step statement to convert

    Returns:
        tuple: (template, class_name)
    """
    s = step_statement.strip()

    # Remove Given/When/Then keywords (case insensitive)
    s = re.sub(r'(?i)^(when|given|then)\s+', '', s)
    
    # Remove ", call table:" and ", with:" suffixes for class naming
    s_for_class = re.sub(r',\s*(?:call table|with)\s*:\s*$', '', s, flags=re.IGNORECASE)

    # Convert quoted strings to 'x'
    template = re.sub(r'"[^"]*"|\'[^\']*\'', 'x', s)

    # Convert numbers (including decimals, currency symbols, etc.) to 'n'
    # Handle currency symbols and various number formats
    template = re.sub(r'[€$£¥]?[-+]?\d+(?:[.,]\d+)*', 'n', template)

    # Create class name
    # Replace quoted strings and numbers for class naming
    class_base = re.sub(r'"[^"]*"|\'[^\']*\'', 'X', s_for_class)
    class_base = re.sub(r'[€$£¥]?[-+]?\d+(?:[.,]\d+)*', 'N', class_base)

    # Remove special characters and convert to words
    class_base = re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]+', ' ', class_base).strip()

    # Create class name preserving Chinese characters
    if class_base:
        # Split by spaces and capitalize each word (but preserve Chinese characters as-is)
        words = class_base.split()
        formatted_words = []
        for word in words:
            if re.search(r'[\u4e00-\u9fff]', word):  # Contains Chinese characters
                formatted_words.append(word)  # Keep Chinese as-is
            else:
                formatted_words.append(word.capitalize())  # Capitalize English
        class_name = f'{step_type}_' + '_'.join(formatted_words)
    else:
        class_name = f'{step_type}_'

    return template, class_name