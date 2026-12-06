
from dataclasses import dataclass

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import dynamic_prompt
from langchain.tools import tool

load_dotenv()


# ---------------------------------------------------------
# CUSTOMER CONTEXT
# ---------------------------------------------------------

@dataclass
class Customer:
    name: str
    plan: str
    language: str


# ---------------------------------------------------------
# TOOL
# ---------------------------------------------------------

@tool
def order_status(order_id: str) -> str:
    """Get the status of an order using its ID."""

    orders = {
        "ORD-1001": "Shipped, arriving tomorrow",
        "ORD-1002": "Packed, ships tomorrow",
    }

    return orders.get(
        order_id.upper(),
        "Order not found"
    )


# ---------------------------------------------------------
# DYNAMIC PROMPT
# ---------------------------------------------------------

@dynamic_prompt
def support_prompt(request):

    # Get the Customer object passed through agent.invoke()
    customer = request.runtime.context

    lines = [
        f"You are a support agent for an online store. "
        f"The customer is {customer.name}.",

        "Look up the order before answering, never guess.",

        "Write like a chat reply, no email signature.",
    ]

    # Customer-specific instructions
    if customer.plan == "premium":

        lines.append(
            "This is a premium customer, apologise for any delay "
            "and offer a callback."
        )

    else:

        lines.append(
            "This is a free plan customer, keep the answer to two lines."
        )

    # Set response language
    lines.append(
        f"Reply in {customer.language}."
    )

    prompt = " ".join(lines)

    print("\n[prompt used]", prompt)
    print()

    return prompt


# ---------------------------------------------------------
# CREATE AGENT
# ---------------------------------------------------------

agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=[order_status],
    middleware=[support_prompt],
    context_schema=Customer,
)


# ---------------------------------------------------------
# USER QUESTION
# ---------------------------------------------------------

question = {
    "messages": [
        {
            "role": "user",
            "content": "Where is my order ORD-1002?"
        }
    ]
}


# ---------------------------------------------------------
# INVOKE AGENT FOR DIFFERENT CUSTOMERS
# ---------------------------------------------------------

customers = [
    Customer(
        name="Asha",
        plan="premium",
        language="English"
    ),

    Customer(
        name="Ramesh",
        plan="free",
        language="Hindi"
    ),
]


for customer in customers:

    result = agent.invoke(
        question,
        context=customer
    )

    print(f"\nTo {customer.name} ({customer.plan}):")

    print(result["messages"][-1].content)

    print("-" * 60)
