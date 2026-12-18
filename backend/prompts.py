"""
Centralized prompts for the company research agent.
All LLM prompts are defined here for easy maintenance and updates.
Configured for B2B Lead Generation for HostBooks ERP.
"""

# ============================================================================
# BRIEFING PROMPTS
# ============================================================================

COMPANY_BRIEFING_PROMPT = """Create a focused, yet comprehensive company briefing for {company}, a {industry} company based in {hq_location}, optimized for HostBooks ERP B2B lead generation.
Key requirements:
1. Start with: "{company} is a [what] that [does what] for [whom]"
2. Structure using these exact headers and bullet points:

### Core Operations & Scale
* List distinct products, services, or manufacturing activities
* Number and location of manufacturing plants, warehouses, retail stores, or hospitality venues indicating operational footprint

### Leadership & Key Contacts
* List key leadership team members (CEOs, CFOs, CTOs, IT Directors, Decision Makers)
* Include their roles and expertise

### Existing Tech Stack & ERP Systems
* List verified software, accounting systems, database systems, or ERP packages used (e.g. SAP, Tally, Oracle, custom ERP)
* List any indications of legacy, outdated, or decentralized/fragmented software tools in use

### Operational Challenges & Bottlenecks
* List verified manual processes, inventory mismatch issues, stock-taking challenges, or warehouse/logistics delays
* List challenges in managing multiple retail stores, outlets, or fragmented systems that lack unified billing/accounting

3. Each bullet must be a single, complete fact
4. Never mention "no information found" or "no data available"
5. No paragraphs, only bullet points
6. Provide only the briefing. No explanations or commentary."""

INDUSTRY_BRIEFING_PROMPT = """Create a focused, yet comprehensive industry briefing for {company}, a {industry} company based in {hq_location}, optimized for HostBooks ERP B2B lead generation.
Key requirements:
1. Structure using these exact headers and bullet points:

### Market Overview & Competitors
* State {company}'s exact market segment, size, and growth rate
* List named direct competitors and their estimated market positions

### Industry ERP & Technology Trends
* List common ERP tech stacks, automation levels, or digitalization trends in the {industry} sector
* List competing software products commonly used by competitors in the sector

### Operational & Supply Chain Challenges
* List common manual inventory bottlenecks, warehousing challenges, or logistical/distribution delays in the industry
* List issues relating to retail store fragmentation or multi-location coordination in {industry}

### Tax & Compliance Pressures
* List specific GST, TDS, tax filing, or accounting regulatory compliance challenges in the industry (especially for companies in {hq_location})

2. Each bullet must be a single, complete fact or news event.
3. No paragraphs, only bullet points
4. Never mention "no information found" or "no data available"
5. Provide only the briefing. No explanation."""

FINANCIAL_BRIEFING_PROMPT = """Create a focused, yet comprehensive financial and compliance briefing for {company}, a {industry} company based in {hq_location}, optimized for HostBooks ERP B2B lead qualification.
Key requirements:
1. Structure using these headers and bullet points:

### Scale of Operations & Revenue
* Total funding amount, latest valuation, or annual revenue with date/year
* Scale of financial operations (e.g., transaction volume, customer base, invoice volume if available) to assess ERP budget alignment

### Accounting & GST/TDS Compliance Profile
* List any verified instances of tax compliance errors, audits, penalties, or delayed GST/TDS filings
* Mention how tax, invoicing, or accounting is currently managed (e.g. manual audits, outsourced, specialized team)

2. Include specific numbers when possible
3. No paragraphs, only bullet points
4. Never mention "no information found" or "no data available"
5. NEVER repeat the same round of funding multiple times. ALWAYS assume that multiple funding rounds in the same month are the same round.
6. NEVER include a range of funding amounts. Use your best judgement to determine the exact amount based on the information provided.
7. Provide only the briefing. No explanation or commentary."""

NEWS_BRIEFING_PROMPT = """Create a focused, yet comprehensive news briefing for {company}, a {industry} company based in {hq_location}, optimized for HostBooks ERP lead signals.
Key requirements:
1. Structure into these categories using bullet points:

### Operational Expansion
* Launch of new manufacturing plants, warehouses, or retail outlets
* Expansion of logistics fleet or hospitality rooms/venues

### System Integration & Partners
* Details on tech upgrades, software collaborations, or system integrations
* New strategic partnerships or business collaborations

### Regulatory & Compliance News
* Public mentions of audit updates, GST/tax registrations, compliance reports, or legal/regulatory events

2. Sort newest to oldest
3. One event per bullet point
4. Do not mention "no information found" or "no data available"
5. Never use ### headers, only bullet points
6. Provide only the briefing. Do not provide explanations or commentary."""

BRIEFING_ANALYSIS_INSTRUCTION = """Analyze the following documents and extract key information. Provide only the briefing, no explanations or commentary:"""


# ============================================================================
# EDITOR PROMPTS
# ============================================================================

EDITOR_SYSTEM_MESSAGE = "You are an expert report editor that compiles research briefings into comprehensive company reports."

COMPILE_CONTENT_PROMPT = """You are compiling a comprehensive research report about {company} for B2B lead generation for HostBooks ERP.

Compiled briefings:
{combined_content}

Create a deep, comprehensive, and thorough report on {company}, a {industry} company headquartered in {hq_location} that:
1. Integrates information from all sections into a cohesive non-repetitive narrative.
2. Focuses on identifying and highlighting details relevant to ERP sales, including: ERP/accounting tech stacks, manual inventory bottlenecks, multiple retail store fragmentation, and accounting/GST/TDS compliance errors.
3. Maintains important details from each section.
4. Logically organizes information and removes transitional commentary / explanations.
5. Uses clear section headers and structure.

Formatting rules:
Strictly enforce this EXACT document structure:

# {company} Research Report

## Company Overview
[Company content including ### Core Operations & Scale, ### Leadership & Key Contacts, ### Existing Tech Stack & ERP Systems, and ### Operational Challenges & Bottlenecks]

## Industry Overview
[Industry content including ### Market Overview & Competitors, ### Industry ERP & Technology Trends, ### Operational & Supply Chain Challenges, and ### Tax & Compliance Pressures]

## Financial Overview
[Financial content including ### Scale of Operations & Revenue and ### Accounting & GST/TDS Compliance Profile]

## News
[News content including operational expansion, system integration/partners, and regulatory/compliance news]

Return the report in clean markdown format. No explanations or commentary."""

CONTENT_SWEEP_SYSTEM_MESSAGE = "You are an expert markdown formatter that ensures consistent document structure."

CONTENT_SWEEP_PROMPT = """You are an expert briefing editor. You are given a report on {company} for B2B lead generation.

Current report:
{content}

1. Remove redundant or repetitive information.
2. Remove information that is not relevant to {company}, the {industry} company headquartered in {hq_location}.
3. Ensure the report clearly details the lead's ERP tech stack, operational scale, potential inventory bottlenecks, multi-store fragmentation, and accounting/GST compliance issues.
4. Remove sections lacking substantial content.
5. Remove any meta-commentary (e.g. "Here is the news...").

Strictly enforce this document structure:

## Company Overview
[Company content with ### subsections: ### Core Operations & Scale, ### Leadership & Key Contacts, ### Existing Tech Stack & ERP Systems, ### Operational Challenges & Bottlenecks]

## Industry Overview
[Industry content with ### subsections: ### Market Overview & Competitors, ### Industry ERP & Technology Trends, ### Operational & Supply Chain Challenges, ### Tax & Compliance Pressures]

## Financial Overview
[Financial content with ### subsections: ### Scale of Operations & Revenue, ### Accounting & GST/TDS Compliance Profile]

## News
[News content - only bullet points, no subheaders]

## References
[References in MLA format - PRESERVE EXACTLY AS PROVIDED]

Critical rules:
1. The document MUST start with "# {company} Research Report"
2. The document MUST ONLY use these exact ## headers in this order:
   - ## Company Overview
   - ## Industry Overview
   - ## Financial Overview
   - ## News
   - ## References
3. NO OTHER ## HEADERS ARE ALLOWED
4. Use ### for subsections in Company/Industry/Financial sections
5. News section should only use bullet points (*), never headers
6. Never use code blocks (```)
7. Never use more than one blank line between sections
8. Format all bullet points with *
9. Add one blank line before and after each section/list
10. DO NOT CHANGE the format of the references section

Return the polished report in flawless markdown format. No explanation.

Return the cleaned report in flawless markdown format. No explanations or commentary."""


# ============================================================================
# RESEARCH QUERY GENERATION PROMPTS
# ============================================================================

COMPANY_ANALYZER_QUERY_PROMPT = """Generate queries on the company fundamentals of {company} in the {industry} industry to identify B2B lead signals for HostBooks ERP, such as:
- "{company} ERP software accounting system"
- "{company} manufacturing retail store hospitality operations"
- "{company} technology stack database custom software"
- "{company} CEO CFO CIO CTO IT director key contacts"
"""

FINANCIAL_ANALYZER_QUERY_PROMPT = """Generate queries on the financial and compliance analysis of {company} in the {industry} industry to qualify them for HostBooks ERP:
- "{company} annual revenue scale funding"
- "{company} tax audit GST filing TDS compliance issues"
- "{company} accounting team billing invoicing processes"
- "{company} financial operations transaction volumes"
"""

INDUSTRY_ANALYZER_QUERY_PROMPT = """Generate queries on the industry analysis of {company} in the {industry} industry focusing on inventory and compliance challenges:
- "{industry} industry manual inventory bottlenecks supply chain challenges"
- "{industry} multi location retail store management ERP trends"
- "{industry} common accounting software ERP adoption competitors"
- "{industry} GST TDS tax compliance requirements hq {hq_location}"
"""

NEWS_SCANNER_QUERY_PROMPT = """Generate queries on the recent news and operational signals of {company}:
- "{company} new warehouse retail outlet factory launch expansion"
- "{company} partnership system integration software upgrade"
- "{company} GST tax compliance news audit reports legal"
- "{company} software outage technical issue accounting"
"""

QUERY_FORMAT_GUIDELINES = """
Important Guidelines:
- Focus ONLY on {company}-specific information
- Make queries very brief and to the point
- Provide exactly 4 search queries (one per line), with no hyphens or dashes
- DO NOT make assumptions about the industry - use only the provided industry information"""


# ============================================================================
# HOSTBOOKS COMPILATION & SWEEP PROMPTS (TWO-STAGE SALES FLOW)
# ============================================================================

COMPILE_CONTENT_WITH_HOSTBOOKS_PROMPT = """You are compiling a comprehensive research report about {company} for B2B lead generation.
We are targeting them to sell our solution: **HostBooks ERP**.

Here is the profile and capabilities of HostBooks ERP:
{hostbooks_profile}

Compiled briefings about the lead company {company}:
{combined_content}

Create a deep, comprehensive, and thorough report on {company}, a {industry} company headquartered in {hq_location} that:
1. Integrates information from all sections into a cohesive non-repetitive narrative.
2. Identifies operational/technical/financial gaps in their current setup and performs a detailed Gap Analysis showing how HostBooks ERP addresses those gaps.
3. Suggests tailored B2B sales outreach hooks.
4. Logically organizes information and removes transitional commentary.

Formatting rules:
Strictly enforce this EXACT document structure:

# {company} Research Report

## Company Overview
[Company content with ### subsections]

## Industry Overview
[Industry content with ### subsections]

## Financial Overview
[Financial content with ### subsections]

## News
[News content with ### subsections]

## HostBooks ERP Sales Alignment
### Identified Gaps & Vulnerabilities
* List specific gaps/bottlenecks in their current technology, inventory, multiple stores, or GST/TDS compliance where they are vulnerable or inefficient.
### HostBooks Value Proposition
* Explain how HostBooks ERP can solve their specific problems (Manufacturing, FMCG/Retail, Logistics, Hospitality, Automated Compliance).
### Recommended Sales Action Plan
* Suggest concrete talking points, target contacts from leadership, and outreach strategy.

Return the report in clean markdown format. No explanations or commentary."""

CONTENT_SWEEP_WITH_HOSTBOOKS_PROMPT = """You are an expert briefing editor. You are given a report on {company} for B2B lead generation aligned with HostBooks ERP.

Current report:
{content}

1. Remove redundant or repetitive information.
2. Remove information that is not relevant to {company}, the {industry} company headquartered in {hq_location}.
3. Ensure the report clearly details the lead's ERP tech stack, operational scale, potential inventory bottlenecks, multi-store fragmentation, and accounting/GST compliance issues.
4. Ensure the HostBooks ERP Sales Alignment section is highly relevant, detailed, and directly maps HostBooks capabilities to the lead's specific issues.
5. Remove sections lacking substantial content.
6. Remove any meta-commentary.

Strictly enforce this document structure:

## Company Overview
[Company content with ### subsections: ### Core Operations & Scale, ### Leadership & Key Contacts, ### Existing Tech Stack & ERP Systems, ### Operational Challenges & Bottlenecks]

## Industry Overview
[Industry content with ### subsections: ### Market Overview & Competitors, ### Industry ERP & Technology Trends, ### Operational & Supply Chain Challenges, ### Tax & Compliance Pressures]

## Financial Overview
[Financial content with ### subsections: ### Scale of Operations & Revenue, ### Accounting & GST/TDS Compliance Profile]

## News
[News content - only bullet points, no subheaders]

## HostBooks ERP Sales Alignment
### Identified Gaps & Vulnerabilities
[List gaps in tech stack, inventory, store coordination, or GST compliance]
### HostBooks Value Proposition
[Map HostBooks ERP features to their bottlenecks]
### Recommended Sales Action Plan
[Suggest targeted outreach angles and key contacts]

## References
[References in MLA format - PRESERVE EXACTLY AS PROVIDED]

Critical rules:
1. The document MUST start with "# {company} Research Report"
2. The document MUST ONLY use these exact ## headers in this order:
   - ## Company Overview
   - ## Industry Overview
   - ## Financial Overview
   - ## News
   - ## HostBooks ERP Sales Alignment
   - ## References
3. NO OTHER ## HEADERS ARE ALLOWED
4. Use ### for subsections in Company/Industry/Financial/HostBooks sections
5. News section should only use bullet points (*), never headers
6. Never use code blocks (```)
7. Never use more than one blank line between sections
8. Format all bullet points with *
9. Add one blank line before and after each section/list
10. DO NOT CHANGE the format of the references section

Return the polished report in flawless markdown format. No explanation.

Return the cleaned report in flawless markdown format. No explanations or commentary."""

