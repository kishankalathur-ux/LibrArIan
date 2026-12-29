from openai_client import ask_openai

response = ask_openai(
    "Introduce yourself as the AI assistant "
    "for a personalised book recommendation website "
    "called LibrArIan."
)

print(response)