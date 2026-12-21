# Prueba mínima: LangChain hablando con el Ollama local
from langchain_ollama import ChatOllama

# Cliente del LLM local. temperature=0 para que la respuesta sea determinista
llm = ChatOllama(
    model="llama3.1:8b",
    base_url="http://127.0.0.1:11434",
    temperature=0,
)

# Enviamos una petición sencilla y mostramos el texto de la respuesta
respuesta = llm.invoke("Responde solo con la palabra OK.")
print(respuesta.content)
