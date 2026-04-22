"""RAG question-answering over a user's resume and job context."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_module.client import call_llm
from app.rag.indexer import build_index, chunk_text, load_index, save_index
from app.rag.retriever import search
from app.repositories.job_repo import JobRepository
from app.repositories.result_repo import ResultRepository
from app.repositories.resume_repo import ResumeRepository

RAG_QA_PROMPT = """\
You are a helpful career advisor. Answer based only on the provided context.
If the answer is not in the context, say "I don't have enough information."

Context:
{context}

Question: {question}
"""


async def rag_ask(
    question: str,
    user_id: str,
    resume_id: str | None,
    job_id: str | None,
    db: AsyncSession,
) -> dict:
    """
    Answer a career-related question using the user's resume and job context.

    Returns:
        {"answer": str, "sources": list[str]}
    """
    resume_repo = ResumeRepository(db)
    job_repo = JobRepository(db)
    result_repo = ResultRepository(db)

    # Collect all relevant texts
    texts: list[str] = []

    if resume_id:
        resume = await resume_repo.get(resume_id)
        if resume:
            if resume.original_text:
                texts.append(resume.original_text)
            if resume.parsed_data:
                texts.append(str(resume.parsed_data))

    if job_id:
        job = await job_repo.get(job_id)
        if job:
            texts.append(job.job_text)
            if resume_id:
                result = await result_repo.get_by_resume_and_job(resume_id, job_id)
                if result and result.full_content:
                    texts.append(result.full_content)

    if not texts:
        return {
            "answer": "No context found. Please upload a resume or specify a job.",
            "sources": [],
        }

    full_text = "\n\n".join(texts)

    # Load or build FAISS index
    cached = load_index(user_id)
    if cached:
        index, chunks = cached
    else:
        chunks = chunk_text(full_text)
        index, chunks = await build_index(chunks)
        save_index(index, chunks, user_id)

    # Retrieve relevant chunks
    relevant_chunks = await search(question, index, chunks, top_k=5)
    context = "\n---\n".join(relevant_chunks)

    # Generate answer
    prompt = RAG_QA_PROMPT.format(context=context, question=question)
    answer = await call_llm(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800,
    )

    return {"answer": answer, "sources": relevant_chunks}
