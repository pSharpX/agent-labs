from config import jinja_env

def load_tourist_advisor_prompt(response_schema = None) -> str:
    template = jinja_env.get_template("/tourist_advisor.j2")
    rendered_prompt = template.render(
        response_schema=response_schema,
    )
    return rendered_prompt

def load_tourist_advisor_discovery_prompt(response_schema) -> str:
    template = jinja_env.get_template("/tourist_advisor/v1_discovery.j2")
    rendered_prompt = template.render(
        response_schema=response_schema,
    )
    return rendered_prompt

def load_code_generator_prompt() -> str:
    template = jinja_env.get_template("/code_generator_v2.j2")
    rendered_prompt = template.render()
    return rendered_prompt

def load_invoice_extractor_prompt() -> str:
    template = jinja_env.get_template("/invoice_extractor.j2")
    rendered_prompt = template.render()
    return rendered_prompt

def load_english_tutor_prompt() -> str:
    template = jinja_env.get_template("/english_tutor.j2")
    rendered_prompt = template.render()
    return rendered_prompt