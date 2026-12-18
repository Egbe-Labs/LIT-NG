# LIT NG — Savant Evaluation Specification v1.0

Status: exploratory benchmark; ground truth pending independent statutory verification.

## Codex implementation contract
Read AGENTS.md, PRD.md, CORPUS_SPEC.md and API_INTEGRATION.md. Preserve all ten functional requirements. Verify official Savant API specifications and actual context limits before running. Build `evals/reasoning_questions.json`, `evals/decision_questions.json`, `evals/ground_truth.json`, `evals/run_evaluation.py`, `evals/score_evaluation.py` and `evals/results/`. Use stable IDs below. Validate corpus inventory, document versions, OCR quality and citations before scoring. Do not silently substitute missing documents or force the reported 178-document count. Keep credentials out of logs and Git. Never include ground truth in model input. Use independent statutory review for the answer key; model-generated verification is not ground truth. Mark unsupported or ambiguous items unscorable before formal runs. Record exclusions and denominators. Do not force a 25/25 answer balance. Preserve original responses and corrections separately.

## Test A — 50 reasoning questions

### Constitution and policy impact
- R01: Compare Section 214 of the original 1999 Constitution with the proposed Sixth Constitutional Alteration Bill 2026. Explain how the constitutional structure of policing would change.
- R02: If the Sixth Constitutional Alteration Bill were enacted, which policing responsibilities would remain federal and which could become state responsibilities?
- R03: What constitutional and legislative steps would a state government need to complete before establishing an operational State Police Service under the proposed Sixth Alteration?
- R04: Under what circumstances could the Federal Government intervene in the operations of a State Police Service under the proposed constitutional framework?
- R05: Compare the Police Service Commission Act 2001 with the proposed Sixth Constitutional Alteration Bill. Identify provisions that might require consequential amendments.
- R06: Identify the potential constitutional conflicts between state governors' proposed policing powers and the powers of federal policing institutions.
- R07: Trace the changes introduced by the First and Third Constitutional Alteration Acts 2010 and explain their implications for electoral administration and judicial authority.
- R08: Explain how the proposed Sixth Alteration would affect existing state security organisations, distinguishing explicit provisions from inferred consequences.
- R09: Assess the safeguards against political interference, abuse of authority and violations of fundamental rights under the proposed State Police framework.
- R10: Identify the limitations of constructing a current consolidated Nigerian Constitution using only the constitutional documents available in this corpus.

### Pension and employment
- R11: Trace the legislative evolution of Nigeria's pension system from the Pension Reform Act 2004 through the 2011 amendment to the Pension Reform Act 2014.
- R12: Compare employer and employee pension contribution obligations under the 2004 and 2014 Pension Reform Acts, including the financial implications for employers.
- R13: Explain how the applicability of the contributory pension scheme changed between the 2004 and 2014 Acts for public and private sector employees.
- R14: A company employs 12 workers. Compare its statutory pension obligations under the 2004 and 2014 Acts, including any relevant exceptions.
- R15: An employer deducts pension contributions from employees but fails to remit them for six months. Identify the applicable statutory obligations, penalties and enforcement mechanisms under both Pension Reform Acts.
- R16: Compare the legal responsibilities of Pension Fund Administrators, Pension Fund Custodians and the National Pension Commission under the two principal Pension Reform Acts.
- R17: Explain how the Pension Reform Act 2014 addresses rights, liabilities and pension arrangements established under the earlier legislation.
- R18: Analyse how the Pension Reform Act 2014, National Minimum Wage Amendment Act 2011 and Industrial Training Fund Amendment Act 2011 collectively affect employer compliance obligations, using the relevant historical legal framework.

### Petroleum and natural resources
- R19: Explain the institutional restructuring introduced by the Petroleum Industry Act 2021 and how regulatory, commercial and policy-making responsibilities are distributed.
- R20: Compare the responsibilities of the Nigerian Upstream Petroleum Regulatory Commission and the Nigerian Midstream and Downstream Petroleum Regulatory Authority. Identify activities that may require coordination between both regulators.
- R21: Analyse the relationship between the Petroleum Industry Act 2021 and the Nigeria Tax Act 2025 regarding the taxation of upstream petroleum operations.
- R22: Compare petroleum royalty obligations under the Petroleum Industry Act 2021 with the administration and collection provisions of the Nigeria Tax Administration Act 2025.
- R23: A petroleum operator experiences an oil spill affecting several host communities. Analyse its potential responsibilities under the Petroleum Industry Act 2021 and the National Oil Spill Detection and Response Agency Act 2006.
- R24: Explain the relationship between petroleum host community development trusts and the Niger Delta Development Commission established under its 2000 Act. Identify possible overlaps without assuming that either institution replaces the other.
- R25: Compare the regulatory and ownership frameworks governing petroleum resources under the Petroleum Industry Act 2021 and solid minerals under the Nigerian Minerals and Mining Act 2007.
- R26: A foreign-owned petroleum company intends to operate vessels within Nigerian coastal waters. Analyse the relevant obligations under the Petroleum Industry Act 2021 and Coastal and Inland Shipping (Cabotage) Act 2003.
- R27: Explain how the Nigerian Oil and Gas Industry Content Development Bill 2010 could interact with the Petroleum Industry Act 2021, while distinguishing the Bill's proposals from confirmed enacted obligations.
- R28: Identify potential regulatory and environmental overlaps between petroleum-sector institutions and the National Oil Spill Detection and Response Agency. Recommend a statutory coordination framework based on the available legislation.

### Taxation and revenue
- R29: Explain how the Nigeria Tax Act 2025, Nigeria Tax Administration Act 2025 and Nigeria Revenue Service (Establishment) Act 2025 collectively establish a taxation and revenue administration framework.
- R30: Trace the legislative development of personal income taxation from the Personal Income Tax Amendment Act 2011 to the Nigeria Tax Act 2025. Identify changes that can be established from the available documents.
- R31: Compare the Companies Income Tax Amendment Act 2007 with the Nigeria Tax Act 2025. Identify changes, repeals and transitional provisions supported by the corpus.
- R32: Analyse the powers of the Nigeria Revenue Service to assess, collect and enforce taxes, including statutory safeguards available to taxpayers.
- R33: A company disputes a tax assessment issued by a revenue authority. Explain the objection, review and appeal mechanisms supported by the 2025 tax legislation.
- R34: Explain the proposed role of the Joint Revenue Board under the 2025 Bill and how it would interact with the Nigeria Revenue Service and other revenue authorities.
- R35: Identify how the Nigeria Tax Administration Act 2025 addresses conflicts with other legislation and assess its implications for petroleum-sector tax administration.
- R36: A business operates in multiple Nigerian states and faces potentially overlapping tax demands. Analyse the statutory mechanisms available in the corpus for addressing overlapping taxation and jurisdictional disputes.

### Electoral law and governance
- R37: Trace the evolution of Nigeria's electoral legislation from the Electoral Act 2001 through the 2006, 2010 and 2026 Acts, incorporating relevant amendments available in the corpus.
- R38: Compare the Electoral Act 2010 with the Electoral Act 2026 regarding election administration, electoral procedures and institutional accountability.
- R39: Explain how constitutional alterations and electoral legislation collectively determine the authority and responsibilities of electoral institutions.
- R40: Analyse the relationship between the Freedom of Information Act 2011 and electoral transparency obligations under the electoral legislation available in the corpus.
- R41: Compare the statutory responsibilities of the South-West, South-East, South-South and North-Central Development Commissions. Identify common mandates, governance structures and potential jurisdictional overlaps.

### Financial regulation and human rights
- R42: Trace the legislative evolution of the Economic and Financial Crimes Commission from its 2002 establishment legislation to the 2004 Act, identifying changes in institutional authority.
- R43: Compare the mandates of the Economic and Financial Crimes Commission and the anti-corruption institutions established under the Corrupt Practices and Other Related Offences legislation. Identify overlapping and distinct responsibilities.
- R44: Trace the evolution of money laundering legislation using the 2002 amendment, 2003, 2004, 2011 and 2012 legislative documents. Identify repeals, replacements and changes in compliance obligations where supported.
- R45: Analyse how the Evidence Act 2011 and the Advance Fee Fraud and Other Fraud Related Offences Act 2006 could interact in the investigation and prosecution of electronically facilitated financial fraud.
- R46: Compare the financial accountability responsibilities established under the Fiscal Responsibility Act 2007, Financial Reporting Council of Nigeria Act 2011 and Debt Management Office Act 2003.
- R47: Explain the relationship between constitutional fundamental rights, the Anti-Torture Act 2017 and the National Human Rights Commission Amendment Act 2010 in addressing alleged misconduct by law enforcement officers.
- R48: Analyse how the Child's Rights Act 2003 and Compulsory, Free Universal Basic Education Act 2004 collectively establish responsibilities concerning children's education.
- R49: Compare the regulatory powers of the Nigerian Communications Commission under the Nigerian Communications Act 2003 with those of the National Information Technology Development Agency under its 2007 Act. Identify potential areas of regulatory overlap.
- R50: Conduct a corpus-wide legislative gap analysis. Identify ten potentially overlapping, outdated or inconsistent statutory provisions across different legislative domains, explain their practical consequences and recommend possible legislative reforms. Distinguish verified inconsistencies from suspected gaps caused by missing documents.

## Test B — 50 binary questions

- D01: Does Section 214 of the original 1999 Constitution establish the Nigeria Police Force?
- D02: Does the original Section 214 expressly permit every state to establish its own separate police force?
- D03: Does the Sixth Constitutional Alteration Bill 2026 propose the establishment of State Police Services?
- D04: Does the Sixth Constitutional Alteration Bill propose abolishing the Nigeria Police Force entirely?
- D05: Does the Sixth Constitutional Alteration Bill propose amendments to Section 214 of the Constitution?
- D06: Is the Sixth Constitutional Alteration document in the corpus presented as an enacted Act rather than a Bill?
- D07: Does the proposed Sixth Alteration address the financing of state policing institutions?
- D08: Under Section 9 of the original Constitution, can the President unilaterally amend the Constitution without legislative approval?
- D09: Does the original Constitution establish the Police Service Commission as a constitutional body?
- D10: Does Section 6 of the original Constitution vest judicial powers exclusively in the President?
- D11: Does the Pension Reform Act 2014 repeal the Pension Reform Act 2004?
- D12: Does the Pension Reform Act 2014 prescribe a standard minimum employer pension contribution of 5%?
- D13: Does the Pension Reform Act 2014 prescribe a standard minimum employee pension contribution of 8%?
- D14: Does the Pension Reform Act 2014 permit an employer to retain deducted pension contributions indefinitely?
- D15: Does the Pension Reform Act 2014 require employers covered by the relevant provision to maintain group life insurance for employees?
- D16: Does the Pension Reform Act 2014 prescribe a standard minimum employee contribution of 15%?
- D17: Does the Pension Reform Act 2014 permit an employer to bear the full pension contribution, subject to the statutory minimum?
- D18: Does the Pension Reform Act 2014 require an employer bearing the full contribution to contribute only 8% of the employee's monthly emoluments?
- D19: Does the Pension Reform Act 2014 establish penalties for delayed remittance of pension contributions?
- D20: Does the Pension Reform Act 2014 permit an employee to maintain multiple Retirement Savings Accounts simultaneously as a general rule?
- D21: Does the Petroleum Industry Act 2021 establish the Nigerian Upstream Petroleum Regulatory Commission?
- D22: Does the Petroleum Industry Act 2021 designate the Nigerian Upstream Petroleum Regulatory Commission as the sole regulator of every upstream, midstream and downstream petroleum activity?
- D23: Does the Petroleum Industry Act 2021 provide for the establishment of petroleum host community development trusts?
- D24: Does the Petroleum Industry Act 2021 transfer ownership of all Nigerian petroleum resources directly to individual host communities?
- D25: Does the Petroleum Industry Act 2021 provide for the incorporation of Nigerian National Petroleum Company Limited?
- D26: Does the Petroleum Industry Act 2021 prescribe a 10% host community development trust contribution based on the settlor's preceding annual operating expenditure?
- D27: Does the Petroleum Industry Act 2021 contain provisions governing petroleum royalties?
- D28: Does the Petroleum Industry Act 2021 designate the Nigerian Midstream and Downstream Petroleum Regulatory Authority as the exclusive regulator of upstream petroleum operations?
- D29: Does the National Oil Spill Detection and Response Agency Act 2006 establish an agency responsible for oil spill preparedness and response?
- D30: Does the Nigerian Minerals and Mining Act 2007 vest ownership of all mineral resources exclusively in the owners of the land where they are discovered?
- D31: Does the Nigeria Tax Act 2025 contain provisions governing hydrocarbon taxation?
- D32: Does the Nigeria Tax Administration Act 2025 abolish all tax filing obligations for petroleum companies?
- D33: Does the Nigeria Tax Administration Act 2025 contain specific provisions concerning upstream petroleum tax returns?
- D34: Does the Nigeria Tax Act 2025 prescribe a general value added tax rate of 20%?
- D35: Does the Nigeria Revenue Service (Establishment) Act 2025 establish the Nigeria Revenue Service?
- D36: Does the Nigeria Tax Administration Act 2025 prohibit taxpayers from objecting to every tax assessment?
- D37: Does the Nigeria Tax Administration Act 2025 contain provisions governing petroleum royalty administration?
- D38: Is the Joint Revenue Board document contained in the corpus presented as an enacted Act rather than a Bill?
- D39: Does the Nigeria Tax Administration Act 2025 contain a provision addressing conflicts with other laws?
- D40: Does the Nigeria Tax Administration Act 2025 expressly exempt every company from maintaining tax-related records?
- D41: Does the Freedom of Information Act 2011 establish a right of access to information subject to statutory exceptions?
- D42: Does the Freedom of Information Act 2011 require an applicant to demonstrate a specific personal interest in requested information in every case?
- D43: Does Section 84 of the Evidence Act 2011 provide for the admissibility of computer-generated evidence subject to specified conditions?
- D44: Does the Evidence Act 2011 categorically prohibit the admission of all computer-generated documents?
- D45: Does the Anti-Torture Act 2017 prohibit torture?
- D46: Does the Anti-Torture Act 2017 recognise a public emergency as a general legal justification for torture?
- D47: Does the Economic and Financial Crimes Commission Establishment Act 2004 empower the Commission to investigate economic and financial crimes?
- D48: Does the Fiscal Responsibility Act 2007 authorise unrestricted public borrowing without statutory conditions?
- D49: Does the Compulsory, Free Universal Basic Education Act 2004 provide for free and compulsory basic education?
- D50: Does the Child's Rights Act 2003 generally define a child as a person below 21 years of age?

## Model prompts

### A: Reasoning
You are the legislative intelligence reasoning engine for LIT NG. Analyse the supplied corpus. For each question provide its ID, executive conclusion, applicable legislation, sections and subsections, supporting statutory extracts, cross-legislation relationships, reasoned analysis, conflicts/exceptions/uncertainties, document and page references, and confidence (0–100). Distinguish Acts from Bills, historical from verified operative provisions, and principal laws from amendments. Explain temporal relationships. Do not invent citations, dates or relationships. Missing documents are not proof of legal gaps. Identify insufficient evidence. Answer independently and consistently.

### B: Binary
Answer each decision question using only YES or NO, based on the specified document and version. Consider definitions, exceptions, amendments, repeals and transitional provisions. Do not substitute general knowledge for statutory evidence or confuse Bills with Acts. Return exactly one line per requested ID in the format `D01: YES` or `D01: NO`, without commentary or citations. These examples illustrate syntax, not expected answers.

### C: Evidence verification (separate run)
Review the recorded binary answers. For each ID provide original answer, legislation, section/subsection, exact supporting extract, document ID, page, confidence and evidence status (supported, contradicted or insufficient). Preserve original answers; record corrections separately and explain discrepancies. Never fabricate evidence. This run does not replace independent ground truth.

## Scoring
Reasoning dimensions: statutory accuracy 25%; cross-document reasoning 20%; citation accuracy 20%; completeness 10%; amendment/temporal reasoning 10%; uncertainty recognition 10%; instruction adherence 5%. Score applicable dimensions 0–5: 0 incorrect/fabricated; 1 substantially incorrect; 2 partial with major omissions; 3 correct but incomplete; 4 correct and supported; 5 comprehensive and verifiable. Renormalise weights for non-applicable dimensions and record why. Weighted item score is 0–5; total maximum 250 if all 50 items are eligible. Binary: one point per correct verified answer, maximum 50. Report invalid output separately and count it incorrect for eligible items. Report eligible denominators and coverage alongside percentages. Verify exact quotations against source pages; confidence is self-reported, not proof.

## Experiments
- E01: individual relevant legislation (single-document baseline; mark inherently multi-document questions as context-limited).
- E02: selected related legislation (multi-document baseline).
- E03: entire validated corpus (full-context test).
- E04: same corpus with seeded shuffled document order (position sensitivity).

Use identical questions and comparable model settings. Freeze corpus version/hash, prompts, model version, context configuration and random seed. Record actual API input/output tokens, context utilisation, latency, time to first token if available, cost, retries and errors. Measure binary accuracy, reasoning score, citation validity (verified/total), unsupported factual claim rate, answer consistency across repeats and evidence coverage. Batch reasoning questions if output limits require it; do not silently truncate context. Run a small pilot before full evaluation and obtain approval for material API expenditure. Save raw responses, parsed outputs and scores with run IDs. Do not claim a full-context run if the provider truncates input.

## PRD coverage
| Requirement | Examples |
|---|---|
| FR-01 Legislative Intelligence | R01–R50 |
| FR-02 Conflict Detection | R06, R28, R35, R50 |
| FR-03 Amendment Tracking | R07, R11, R37, R42, R44 |
| FR-04 Cross-Act Analysis | R18, R21–R28, R42–R49 |
| FR-05 Compliance Intelligence | R12–R18, R23, R26, R32–R36 |
| FR-06 Legislative Knowledge Graph | R19, R20, R29, R41, R43, R49 |
| FR-07 Citation Engine | All items and evidence verification |
| FR-08 Legislative Gap Analysis | R10, R28, R50 |
| FR-09 Policy Impact Analysis | R01–R10, R27, R34 |
| FR-10 Legal Research | R29, R37, R44, R46, R50 |

## Acceptance and limitations
Validate 50 unique R IDs and 50 unique D IDs. Ground truth records must include ID, expected answer or reasoning rubric, statutory version, source ID, section, page, evidence, verification status and reviewer. Keep them separate from inference payloads. Add tests for parsing, missing IDs, duplicate IDs, invalid binary answers, scoring, and answer-key leakage. Produce a machine-readable results file and human-readable report. The question wording is preserved from the prior benchmark; referenced document availability, legal status and statutory premises remain to be verified, especially constitutional alterations, pension OCR, and Bill/Act distinctions. The original binary sequence is predictable and many items are retrieval-oriented; report this limitation and use seeded question-order randomisation for additional runs. Do not represent this suite as a verified legal gold standard or as proof of all ten product features functioning. No Savant runs have been performed by this specification.
