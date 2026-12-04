# Model Forge large source and 8K texture candidate

- Confirmed independent 32 MiB source/file guards, 7,000,000-character embedded UV paint guard, and 4096 texture metadata/import ceiling.
- Candidate: 128 MiB source, 96 MiB data URI, 64 MiB individual PNG/JPEG input, 8192 dimensions. Large source stays verbatim; native mesh validation is retained. No automatic downsampling of stored source.
- Scope is the client import and native texture acceptance. Account storage, revision history limits, physical GPU capacity, real image decoding and live release remain separate verification items. Existing sealed payload and production receipts are not changed.
- Regression fixture exercises a source larger than 32 MiB and rejection beyond 128 MiB. Candidate build must run against the published baseline and receive fresh runtime validation before deployment.
