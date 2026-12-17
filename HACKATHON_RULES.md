# 2026 Bittensor Global Hackathon — Live Rules & Zero-TAO Strategy Verification

> **Verified Source**: `https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon`  
> **Live Verification Date**: `2026-12-17` (CST / UTC+8)  
> **Host**: Federation (with Bitstarter & Opentensor Foundation ecosystem judges)  
> **Mode**: Online (`$17,000 USD` Total Prize Pool)

---

## 1. Official Schedule & Submission Deadline

All rules/roster deadlines are anchored in **UTC+8** (with HackQuest widget timestamps shown in UTC):
- **Registration & Submission Window**: `Nov 26, 2026 16:00 UTC` (`Nov 27, 2026 00:00 UTC+8`) – **`Jan 19, 2027 15:59 UTC` (`Jan 19, 2027 23:59 UTC+8`)**
- **Rosters Lock**: `Jan 19, 2027 23:59 (UTC+8)` (`1–5` members per team; 1 team / 1 project per participant)
- **Checkpoints & Sprints**:
  - Phase 1 (Registrations Open): `Nov 26 – Nov 27, 2026`
  - Phase 2 (Ideation & Technical Exploration): `Nov 29 – Dec 4, 2026`
  - Checkpoint #1 (Project Proposal): `Nov 30 – Dec 9, 2026`
  - Phase 3 (Core Building Sprint): `Dec 6 – Dec 18, 2026`
  - Checkpoint #2 (Working Prototype): `Dec 13 – Dec 22, 2026`
  - Holiday Break: `Dec 22, 2026 – Jan 3, 2027`
  - Phase 4 (Testing, Iteration & Finalization): `Jan 3 – Jan 18, 2027`
- **Reward Announcement**: `Jan 23, 2027 15:59 UTC` (`23:59 UTC+8`)
- **Payout Terms**: On-chain **USDC** transfer within 30 days of winner announcement, subject to standard KYC/sanctions compliance.

---

## 2. Tracks & Prize Breakdown (`$17,000 USD` Total)

| Track | Pool (USD) | Prize Distribution | Requires NetUID / TAO? |
|---|---|---|---|
| **Track 1: Build a Subnet** | `$11,000` | 1st `$7,000`, 2nd `$2,000`, 3rd `$1,000` (+ Bitstarter Incubation Fast Track), 10 Community × `$100` | **Yes** (Testnet Subnet deployment & NetUID required) |
| **Track 2: Developer Tools & Infrastructure** | `$3,000` | 1st `$1,500`, 2nd `$1,000`, 5 Community × `$100` (`$500`) | **No ($0 TAO)** |
| **Track 3: Build with Bittensor Subnets** | `$3,000` | 1st `$1,500`, 2nd `$1,000`, 5 Community × `$100` (`$500`) | **No ($0 TAO)** for read-only / public subnet tooling |

---

## 3. Track-Specific Judging Criteria

### Primary Target: Track 2 — Developer Tools & Infrastructure (`$3,000`)
Eligible focus areas listed on HackQuest:
- **Subnet monitoring and analytics dashboards** (real-time visibility into subnet health, emissions, rankings, and consensus anomalies)
- **Testnet explorers and debugging tools** (troubleshoot network calls, state, and weight updates)
- **Miner and validator testing frameworks** (offline simulation / edge-case stress testing)
- **Performance monitoring and evaluation systems**
- **Subnet SDKs and kits** (low-boilerplate modular templates)

**Weighted Judging Rubric (100%)**:
1. **Practical utility and impact (25%)**: Tangible improvements to developer productivity, accessibility, operational efficiency, and reliability.
2. **Technical execution and reliability (25%)**: Code quality, completeness, testing, security considerations, and error handling.
3. **Developer experience and ease of adoption (15%)**: Intuitiveness, documentation quality, easy installation, and low learning curve.
4. **Interoperability and extensibility (15%)**: Compatibility with Bittensor infrastructure, modularity, and maintainability.
5. **Problem relevance and significance (10%)**: Addresses a genuine gap in Bittensor developer/infrastructure tooling.
6. **Originality and differentiation (10%)**: Meaningful improvement over existing tools and workflows.

### Secondary Compatible Track: Track 3 — Build with Bittensor Subnets (`$3,000`)
- Product relevance & utility (20%), Effective use of Bittensor subnets (20%), Creativity & innovation (15%), Technical execution & reliability (15%), Product design & UX (10%), Competitive advantage (10%), Growth & commercialization (10%), plus **Multi-Subnet Bonus (up to +10 pts for 2–5+ distinct subnets)**.

---

## 4. Official Submission Requirements Checklist

Per the HackQuest *Submission Requirements* section:
1. **Project Overview & Track Selection**: Project name, concise description, and selected track (**Track 2: Developer Tools & Infrastructure**).
2. **GitHub Repository & Working Prototype**: Open-source repository with clear setup instructions, technical documentation, and functional proof of concept.
3. **Demo Video**: Demo video or live product walkthrough showcasing core functionality.
4. **Testnet Deployment**: **Only required for Track 1** (*"Deploy a live subnet on Bittensor Testnet and provide your Testnet NetUID"*). Track 2 does **not** require registering a NetUID or spending TAO.
5. **Short Pitch**: Written summary or brief pitch deck explaining adoption / go-to-market strategy.
6. **Disclosure Rule**: Pre-existing projects are allowed only with explicit disclosure; judges evaluate new code built during the hackathon.

### Official Judges Listed
- **Bitstarter** — Paul Bernheim
- **General Tensor** — Pap
- **Yuma Group** — Lindsay Stone
- **Dendrites (Subnet 114)** — Aleksander Muszyński
- **Score (Subnet 44)** — Max
- **Openroboto (Subnet 80)** — Cameron

---

## 5. `$0.00` Capital Strategy (`taopulse-audit`)

Why **`taopulse-audit`** targets **Track 2: Developer Tools & Infrastructure (`$3,000`)** at strictly **`$0` cost**:
1. **Zero TAO / Zero NetUID Registration**: Queries official public read-only Subtensor JSON-RPC nodes (`https://test.finney.opentensor.ai:443`, `https://entrypoint-finney.opentensor.ai:443`, `https://bittensor-finney.api.onfinality.io/public`) using an explicit read-only RPC allowlist (`author_submitExtrinsic` blocked).
2. **Zero Heavy Substrate / C-Extension Dependencies**: Implements a pure-Python (`>=3.10` stdlib only) Substrate SCALE binary codec + Blake2b SS58 address encoder verified byte-for-byte against `opentensor/subtensor` (`DynamicInfo`, `SubnetHyperparams`, `NeuronInfo`).
3. **Directly Hits Track 2's Highest-Weighted Criteria**:
   - Real-time multi-subnet telemetry & consensus anomaly detector (validator weight-copying cosine similarity, Gini/top-k stake & incentive concentration, stale validator-permit ratio, epoch stall checks).
   - Deterministic offline replay (`audit --strict`) with canonical SHA-256 verification for CI / miner-validator test suites.
   - Zero-dependency static HTML audit dashboard (`docs/index.html`) deployable directly on GitHub Pages.
