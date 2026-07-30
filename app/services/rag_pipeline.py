from typing import List
from haystack import Pipeline, component
from haystack.dataclasses import ChatMessage, Document
from haystack.components.embedders import SentenceTransformersTextEmbedder
from haystack_integrations.document_stores.weaviate import WeaviateDocumentStore
from haystack_integrations.components.retrievers.weaviate import WeaviateEmbeddingRetriever
from haystack_integrations.components.generators.google_genai import GoogleGenAIChatGenerator

@component
class MessageBuilder:
    @component.output_types(messages=List[ChatMessage], documents=List[Document])
    def run(self, question: str, documents: List[Document]):
        context_string = "\n".join([doc.content for doc in documents])
        prompt_text = f"""
        مهمتك هي الإجابة على سؤال المستخدم مباشرة باللغة العربية، باستخدام السياق المقدم فقط.

        - إذا كان السؤال يتطلب عملية حسابية (مثل حساب المتوسط، الأرخص، أو الأغلى)، قم بإجراء الحساب مباشرة من الأرقام في السياق وقدم الإجابة النهائية.
        - عند السؤال عن "السعر" أو "الأسعار"، استخدم حقل "Amount" لإجراء العمليات الحسابية.
        - لا تعلق على جودة البيانات أو تذكر أنها قد لا تكون دقيقة. نفذ المطلوب فقط.
        - إذا كانت المعلومات المطلوبة غير موجودة نهائياً في السياق، قل "المعلومات المطلوبة غير متوفرة".
        - العملة هي الريال السعودي

        السياق:
        {context_string}

        السؤال: {question}
        """
        messages = [ChatMessage.from_user(prompt_text)]
        return {"messages": messages, "documents": documents}

def get_rag_pipeline() -> Pipeline:
    document_store = WeaviateDocumentStore(url="http://localhost:8080")
    text_embedder = SentenceTransformersTextEmbedder(model="akhooli/Arabic-SBERT-100K")
    retriever = WeaviateEmbeddingRetriever(document_store=document_store, top_k=10)
    message_builder = MessageBuilder()
    chat_generator = GoogleGenAIChatGenerator(model="gemini-1.5-flash")

    rag_pipeline = Pipeline()
    rag_pipeline.add_component("text_embedder", text_embedder)
    rag_pipeline.add_component("retriever", retriever)
    rag_pipeline.add_component("message_builder", message_builder)
    rag_pipeline.add_component("llm", chat_generator)

    rag_pipeline.connect("text_embedder.embedding", "retriever.query_embedding")
    rag_pipeline.connect("retriever.documents", "message_builder.documents")
    rag_pipeline.connect("message_builder.messages", "llm.messages")
    
    return rag_pipeline

rag_pipeline = get_rag_pipeline()