# Grounding investigation

The previous worker raised insufficient primary evidence. The prompt accepted factual claims, supplied related titles and asked for no direct quotation. The validator compared tokens only to the cleaned body. 396 successfully extracted company articles still contained anchor markup. The original generated text was unavailable, so individual historical model failures cannot all be attributed to a single cause.

The prompt now asks for primary-body quotations. After a validation error the final generation drops related context. Unexpected company names fail immediately. The same validation rules gate both generations. Related titles use company scope and fallback descriptions lose anchor markup. Tests reject repeated unsupported evidence and persist only a validated second answer. Zero outbox grounding failures were recorded at sampling. The number of rejected first generations is unknown.
