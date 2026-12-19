
import re
import sys

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import (
    PIIMiddleware,
    PIIDetectionError,
)
from langchain_core.messages import HumanMessage

load_dotenv()

# Print output correctly using UTF-8 encoding
sys.stdout.reconfigure(encoding="utf-8")


# --------------------------------------------------
# CUSTOM PII DETECTOR: INDIAN PHONE NUMBER
# --------------------------------------------------

def indian_phone(content: str) -> list[dict]:
    """
    Detect Indian mobile numbers.

    Supports:
    9876543210
    98765 43210
    +91 9876543210
    +91-9876543210

    Returns matching text and its position.
    """

    # Indian mobile number pattern:
    # Optional +91 country code
    # Mobile number starts with 6, 7, 8, or 9
    pattern = r"\b(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b"

    matches = []

    # Find all phone numbers in the input message
    for match in re.finditer(pattern, content):

        # PIIMatch-style dictionary:
        # type  = category of PII
        # value = actual matched text
        # start = starting character position
        # end   = ending character position
        matches.append({
            "type": "phone",
            "value": match.group(0),
            "start": match.start(),
            "end": match.end(),
        })

    return matches


# --------------------------------------------------
# CREATE AGENT WITH BUILT-IN PII MIDDLEWARE
# --------------------------------------------------

agent = create_agent(

    # LLM that will answer the customer
    model="openai:gpt-4o-mini",

    # No tools are required for this example
    tools=[],

    # Instructions given to the LLM
    system_prompt=(
        "You are a support agent. "
        "Confirm what the customer told you in one line."
    ),

    # Register built-in middleware
    middleware=[

        # Detect email addresses and replace them
        # with [REDACTED_EMAIL]
        PIIMiddleware(
            "email",
            strategy="redact",
            apply_to_input=True,
        ),

        # Detect credit card numbers and mask them
        # Example: ****-****-****-1111
        PIIMiddleware(
            "credit_card",
            strategy="mask",
            apply_to_input=True,
        ),

        # Custom detector for Indian phone numbers
        # Replace detected phone numbers with
        # [REDACTED_PHONE]
        PIIMiddleware(
            "phone",
            detector=indian_phone,
            strategy="redact",
            apply_to_input=True,
        ),
    ],
)


# --------------------------------------------------
# CUSTOMER MESSAGE
# --------------------------------------------------

message = (
    "Hi, I am Asha. Mail me at asha.k@example.com "
    "or call 9876543210. "
    "I paid with card 4111 1111 1111 1111."
)


# --------------------------------------------------
# EXECUTE AGENT
# --------------------------------------------------

result = agent.invoke({
    "messages": [
        {
            "role": "user",
            "content": message,
        }
    ]
})


# --------------------------------------------------
# DISPLAY ORIGINAL MESSAGE
# --------------------------------------------------

print("What customer typed:")
print(" ", message)


# --------------------------------------------------
# DISPLAY SANITIZED MESSAGE
# --------------------------------------------------

print()
print("What the model received:")

# Middleware modifies the human message
# before it is passed to the model.
print(" ", result["messages"][0].content)


# --------------------------------------------------
# DISPLAY MODEL ANSWER
# --------------------------------------------------

print()
print("Answer:")

# Last message contains the final AI response
print(" ", result["messages"][-1].content)
