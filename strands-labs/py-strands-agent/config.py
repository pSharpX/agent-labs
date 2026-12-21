from jinja2 import Environment, FileSystemLoader, StrictUndefined
from langfuse import get_client

def init_langfuse_client():
    langfuse = get_client()
    # Verify connection
    if langfuse.auth_check():
        print("Langfuse client is authenticated and ready!")
    else:
        print("Authentication failed. Please check your credentials and host.")

def init_jinja_env():
    return Environment(
        loader=FileSystemLoader("src/prompts"),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
        undefined=StrictUndefined,
    )

jinja_env = init_jinja_env()