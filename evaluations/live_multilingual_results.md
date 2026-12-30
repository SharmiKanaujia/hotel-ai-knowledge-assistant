

\# Live Multilingual RAG Evaluation



\## Configuration



\- Embedding model: intfloat/multilingual-e5-large

\- Retrieval: Hybrid

\- LLM: amazon.nova-lite-v1:0

\- AWS region: ap-southeast-2

\- Evaluation cases: 8



\## Results



\- Supported Japanese questions: 2/2 correct

\- Unsupported English/Japanese questions: 6/6 refused

\- Unsupported answers with empty sources: 6/6

\- Overall: 8/8 expected behaviors observed



\## Observations



\- Japanese supported answers were returned in Japanese.

\- Unsupported questions received the exact configured refusal.

\- No unsupported answer retained document sources.

\- Bedrock latency ranged from 816.94 ms to 6725 ms.

\- Supported responses included some retrieved sources that

&#x20; were not necessary to substantiate the answer.



\## Limitations



\- Small evaluation sample.

\- Results are not a guarantee against hallucinations.

\- Source attribution precision needs improvement.

\- E5 Large deployment cost and resource requirements

&#x20; still need assessment.

\- Prefix handling should be independently verified.
