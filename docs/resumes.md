# Optional résumé review

**CC-SK1 update.** Explicit skills lists use the catalogue software vocabulary. Projects, internships, work experience and certifications additionally use a bounded [technical phrase list and reviewed aliases](../backend/app/services/software.py). Prose recognition requires a source match. It excludes unsupported names, negated lines and contact information. Experience is not a new stored profile field. Review candidates by source line. Only checked positive declarations participate. Ambiguous Java requires vendor selection. Manual [supported lookup](skill_normalization.md#supported-lookup-for-cc-sk1) can help resolve other terms. Extraction remains conservative and can miss paraphrases or uncommon tools.

Run the [local O*NET import](occupation_import.md) and install the parser extra in the backend environment.

```sh
python -m pip install -e '.[resume]'
```

Keep FastAPI and the frontend on loopback. The file picker supports .pdf and .docx. A missing parser or catalogue leaves manual entry available. Never use a private résumé as a test fixture.

## Student workflow

1. On **Your profile**, expand **Start with a résumé**. Remove identifying details first. Choose a text-based file up to 2 MiB, agree to one local review and press **Review résumé**. Selecting a file alone sends nothing.
2. Inspect the extracted line numbers and text. Check each skill you actually have. Exact labels are suggested but unchecked. For approximate or ambiguous matches, choose a specific concept using its definition and ID. You can correct a suggestion using another vocabulary entry. Changing the choice clears the checkbox.
3. Edit qualifications, projects and certifications before checking **Include**. Keep only relevant information. Unrecognized headings or unusual layouts can put unrelated lines in a section. Uncheck them. **Discard résumé** clears the review. Navigating away also closes an unmerged review.
4. **Add selected** changes only this tab's form. Existing skill answers take precedence. A duplicate skill blocks the whole merge until resolved. Existing education and interests stay intact. Inspect the form, edit or remove entries and validate again. Validation alone never saves a profile. A separate account sign-in, storage consent and explicit save are required for persistence. Refresh to clear the unsaved form on a shared device.

Résumé skills use `source=resume_self_reported`, explicit possession, unknown initial proficiency and a selected `canonical_element_id`. Editing the name manually resets the origin to `self_reported` and clears the ID. Both sources are student assertions. The API does not accept a verified source. A claimed ID must agree with the current catalogue name for matching. Stale choices cannot grant a different skill. Missing skills remain unknown.

Only confirmed positive skills contribute preparation under the existing rankers' gates. Only explicit absence with suitable occupational evidence can become a default learning priority. A student can still choose practice in a skill they have. The three new context lists accept 15 entries each, 120 characters each. They stay separate from education level, field of study and subjects. No credential, project, or course title establishes possession, completion, eligibility or proficiency.

## Transport and processing

`POST /resumes/review` accepts one raw body with `X-Resume-Consent: review` and Content-Type `application/pdf` or `application/vnd.openxmlformats-officedocument.wordprocessingml.document`. No multipart form, filename, cookie, owner ID or profile is needed. The browser restricts the destination to loopback and rejects redirects. The endpoint returns no-store proposals with catalogue generation, vocabulary, candidate matches, line numbers and bounded context entries. It never returns the whole document or a storage reference. Error statuses include 403 consent, 408 upload deadline, 413 too large, 415 format mismatch, 422 unreadable or unsafe input, 429 busy and 503 unavailable dependencies or catalogue.

- The backend checks declared and streamed sizes, signature and format structure. Two concurrent reviews per API process, 15 seconds to receive bytes and eight seconds for a one-shot parser. The parent samples worker RSS every 50 ms during processing and terminates it above 256 MiB. POSIX workers have 4/5 second soft/hard CPU limits and zero file-write and core-dump limits. Linux also limits address space to 384 MiB. Sampled RSS can briefly exceed the threshold. These checks reduce risk and do not provide a full OS sandbox.
- Upload bytes and parser output pass through memory and pipes. No original file, temporary extraction directory, raw text log, provider call, embedding cache or database write is part of review. Worker stderr is discarded and backend secrets are excluded from its environment. Cancellation discards the browser response. A running worker may finish within its deadline. Use trusted local hosting without body tracing, proxy spooling or telemetry. This workflow does not guarantee secure memory erasure or detect every malicious file.
- PDF parsing uses strict pypdf, at most 12 pages and 12 MiB of decoded page contents. Protected PDFs, forms and detected active content are rejected. A blank or image-only PDF yields a text-export message. There is no OCR. Mixed documents can yield partial text. See [pypdf extraction limitations](https://pypdf.readthedocs.io/en/stable/user/extract-text.html).
- DOCX parsing checks package type, root relationship, paths, duplicate names, CRCs, compression methods, ratio (150:1), 256 entries and 12 MiB total declared expansion. Hardened XML processing rejects DTDs. No archive members are extracted to disk. Detected macros, embedded objects and external non-hyperlink relationships are rejected. Links are never followed. Only Word body paragraphs, including tables, supply text.
- Both formats allow 60,000 extracted characters. Recognition uses English headings such as Education, Skills, Projects and Certifications. Fuzzy comparison is confined to skill-list entries. Projects and certifications may suggest whole canonical labels. The matcher examines up to 150 distinct terms and returns at most 50 skill proposals. Common contact patterns and some negations are skipped. This is a heuristic, not redaction. Names and other identifying details can remain. Unsupported skills can be entered manually.

For untrusted public deployment, separately review OS isolation, network restrictions, rate limits, dependency patching and malware controls. See the [OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

## Repeat browser verification

Use the [local browser server setup](gemini.md#repeat-the-live-browser-regression) with a disposable database, setting `LLM_API_KEY=''`, `LLM_MODEL=''` and `HF_HUB_OFFLINE=1` on the backend process. Skip the Gemini test. Install the dev and resume extras into .venv and use Chrome and Playwright Core 1.66.1 as described there. From the root run these tests with NODE_PATH and CHROME_PATH exported.

```sh
node frontend/tests/resumes.cjs
node frontend/tests/accounts.cjs
```

The résumé test constructs non-personal PDF, image-only PDF and DOCX bytes in memory. It uses the actual review API and local catalogue. Stop both servers and discard the disposable account database after testing.

The [offline extraction evaluator](../evaluation/extraction.md) accepts separately permissioned, manually reviewed documents. It has no upload or account integration.
