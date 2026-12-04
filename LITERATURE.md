# What is already published on this question

Compiled December 4, 2026. Every citation below was verified against Crossref or
OpenAlex rather than recalled. Where a magnitude could not be verified from a
source I could actually open, it is marked UNVERIFIED and the reason is given.
A number repeated confidently from memory is how a literature review becomes
wrong, and this project's whole premise is checking machine-generated claims
against primary sources.

---

## The short version

The core hypothesis of this project is already published. Twice.

State legislative polarization raising state government bond yields is Li, Tang
and Cloyd (2024). The GO-versus-revenue mechanism test, which the original
project sketch treated as its clever contribution, is reported in that same
paper. Political alignment between a city and its governor lowering municipal
borrowing costs is Dagostino and Nakhmurina, which moved from working paper to
the *Journal of Accounting Research* in 2026.

This is not a reason to abandon the project. It is a reason to reframe it from
"a new finding" to "a replication plus an extension," which is a more honest
description of what a project at this scale can deliver, and a far better
position to be in than discovering the overlap after writing a paper. It also
supplies something valuable: an external benchmark. A pipeline that cannot
roughly reproduce a published coefficient on comparable data is a pipeline with
a bug, and that is a test worth having.

---

## The two papers that occupy this question

### Li, Tang and Cloyd (2024)

> Li, Pei; Tang, Leo; Cloyd, C. Bryan. "Political polarization and state
> government bonds." *Global Finance Journal* 63 (2024): 101039.
> DOI [10.1016/j.gfj.2024.101039](https://doi.org/10.1016/j.gfj.2024.101039)

Verified via Crossref: authors, journal, volume, article number and DOI all
confirmed. OpenAlex reports 6 citations and `oa_status: closed`.

This is the paper this project would be replicating. It measures polarization as
the ideological distance between Democratic and Republican members of state
legislative chambers, which is the same Shor-McCarty construction already built
in `data/processed/polarization_state_year.csv`. It finds a positive relation
between polarization and state bond yields, and reports the effect as larger for
general obligation bonds than for revenue bonds.

**The magnitude is UNVERIFIED.** Three things are true and must not be blurred
together:

1. An earlier note in this repository recorded 7.81 basis points per standard
   deviation. That figure's provenance is not documented and should be treated
   as unsourced.
2. A web search reported that a 2018 working paper version gives 14.7 basis
   points per standard deviation, plus $4.3 million in additional total interest
   expense for an average issue.
3. The published 2024 version is paywalled. ScienceDirect serves a CAPTCHA to
   automated requests, OpenAlex holds no abstract, and there is no open-access
   copy.

So the headline number is unresolved. Resolving it means opening the PDF through
a library proxy and reading the abstract. Until then, no basis-point figure from
this paper should appear in any write-up. This matters more than it looks,
because that number is the benchmark the pipeline would be validated against.

### Dagostino and Nakhmurina (2026)

> Dagostino, Ramona; Nakhmurina, Anya. "Partisan Cities: How State-Local
> Political Alignment Shapes Credit Risk and Information Processing in the
> Municipal Bond Market." *Journal of Accounting Research* 64, no. 4 (2026):
> 1733-1770. DOI [10.1111/1475-679x.70041](https://doi.org/10.1111/1475-679x.70041)
>
> Earlier working paper: SSRN 4480061, DOI 10.2139/ssrn.4480061 (2023).

Verified via Crossref and OpenAlex. 8 citations. An earlier note in this
repository described this as a working paper; that is now out of date.

Cities whose leaders share the governor's party pay roughly 9 basis points less
to borrow, on 1,045 US cities over 2005-2019. The effect is reported as stronger
for riskier bonds, in states where governors hold more authority, and for
fiscally dependent cities. Aligned cities also receive more state aid during
fiscal distress. A talk version of the same work gives 8 basis points, so the
exact figure varies by version; both are UNVERIFIED here, taken from search
result summaries rather than from the paper itself.

The mechanism is the useful part. It is not that polarization is bad for its own
sake, but that **political alignment changes market expectations about whether a
state will support a local issuer under fiscal strain.** That framing is
confirmed in the authors' own later review (below), and it is a cleaner
mechanism than "gridlock is risky."

---

## The authors' own survey of the field

> Nakhmurina, Anya; Dagostino, Ramona. "Monitoring in Municipal Market: Evidence
> and Suggestions for Future Research." Prepared for the Pension Research Council
> Symposium, April 30 to May 1, 2026. Marked PRELIMINARY, DO NOT CITE.

Retrieved as an open PDF from the Wharton Pension Research Council site and read
in full. It is explicitly marked not for citation, so it is used here as a map of
the field rather than as a source, and it should not appear in a reference list.

What it is good for: context and a curated bibliography. Useful facts it states
with citations, worth re-verifying before any of them is repeated in a paper:

- The US municipal market is about $4.4 trillion across roughly 50,000 issuers.
- Roughly 70 percent of outstanding bonds are held directly or indirectly by
  individual households, many of them retirees. This market is retail, not
  institutional, which is unlike almost every other fixed income market.
- The Tower Amendment has since 1975 barred the SEC from imposing disclosure
  requirements directly on municipal issuers. Federal regulatory authority here
  is genuinely constrained, which is why so much of the literature is about
  monitoring substitutes.

It also makes the point that state oversight of localities is not politically
neutral, which is the mechanism behind the Partisan Cities result.

---

## Nearby work worth knowing

Verified bibliographic details; findings as described by their abstracts or by
the review above, not independently checked.

| Paper | Why it matters here |
|---|---|
| Chen, Li and Liu (2022), "The price of political polarization: Evidence from municipal issuers during the coronavirus pandemic," *Finance Research Letters*, DOI 10.1016/j.frl.2022.102781 | County-level polarization and offering yields during COVID. Open access via PMC. A search summary reported "0.8%" per standard deviation; that figure is UNVERIFIED and the units are ambiguous. |
| Gao, Lee and Murphy (2019), "Municipal Borrowing Costs and State Policies for Distressed Municipalities," *Journal of Financial Economics* 132(2): 404-426 | State intervention regimes move local borrowing costs. The closest thing to a policy-variation design in this area. |
| Cornaggia, Cornaggia and Israelsen (2018), "Credit Ratings and the Cost of Municipal Financing," *Review of Financial Studies* 31(6): 2038-2079 | Ratings are not a neutral pass-through. Relevant if ratings are ever used as an outcome. |
| Butler, Fauver and Mortal (2009), "Corruption, Political Connections, and Municipal Finance," *Review of Financial Studies* 22(7): 2873-2905 | The founding result that state-level political variables price into municipal debt. |
| Choi and Gupta-Mukherjee (2024), "Public sector unions and municipal debt," *Global Finance Journal* 60, DOI 10.1016/j.gfj.2024.100968 | A state-level political-economy variable and state bond yields, same journal and year. An obvious omitted-variable candidate. |
| Smull, Kodra, Stern et al. (2023), "Climate, race, and the cost of capital in the municipal bond market," *PLoS ONE*, DOI 10.1371/journal.pone.0288979 | Open access and methodologically close. A good model for how to write up a municipal-yield cross-section honestly. |
| Garrett and Ivanov (2022), "Gas, Guns, and Governments: Financial Costs of Anti-ESG Policies" | State political decisions with a measurable price in the muni market. A cleaner identification strategy than polarization indices. |
| Dai and Zhang (2019), "Political Uncertainty and Finance: A Survey," *Asia-Pacific Journal of Financial Studies*, DOI 10.1111/ajfs.12257 | 78 citations. The right place to start for the general framing. |

---

## On the independent variable itself

> Remmel, Megan L.; Mondak, Jeffery J. "Three Validation Tests of the
> Shor-McCarty State Legislator Ideology Data." *American Politics Research*
> (2020). DOI [10.1177/1532673x20914621](https://doi.org/10.1177/1532673x20914621)

This validates the measure this project's independent variable is built from. It
is closed access and has not been read. It should be read before the measure is
defended in writing, because "my key regressor has a published validation
literature and I have not looked at it" is a bad position in front of a reviewer.

> Handan-Nader, Cassandra; Myers, Andrew; Hall, Andrew B. "Polarization and state
> legislative elections." *American Journal of Political Science* (2025).
> DOI 10.1111/ajps.12973

Open access, 18 citations. Recent work on where state legislative polarization
comes from. Relevant to the endogeneity problem: if polarization is driven by
who runs and wins, then it is not plausibly exogenous to state fiscal conditions,
and the identification section has to say so.

---

## What this means for the project

1. **The headline hypothesis is taken.** Reframe as replication plus extension.
   Decide what the extension actually is before collecting more data.
2. **The GO-versus-revenue mechanism test is also taken.** It is in Li, Tang and
   Cloyd. If it stays in this project it is a replication of their mechanism
   test, which is fine, but it should be labelled as such.
3. **The benchmark number is unresolved.** Get the Li, Tang and Cloyd PDF. Until
   then there is no external figure to validate a pipeline against.
4. **An extension nobody appears to have done:** every paper here uses bond
   yields. None uses the Census state government fiscal accounts. That is partly
   because the fiscal accounts are a much weaker measure, which is a real
   problem rather than an opportunity, but the combination of a slow-moving
   balance-sheet outcome with a slow-moving political measure is at least
   unoccupied ground.
5. **Read Remmel and Mondak before defending the measure.**

## Sources

- [Political polarization and state government bonds (ScienceDirect record)](https://www.sciencedirect.com/science/article/abs/pii/S104402832400111X)
- [Partisan Cities, Journal of Accounting Research](https://onlinelibrary.wiley.com/doi/10.1111/1475-679x.70041)
- [Partisan Cities, SSRN working paper](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4480061)
- [The price of political polarization, Finance Research Letters](https://www.sciencedirect.com/science/article/pii/S1544612322000940)
- [Monitoring in Municipal Market (Wharton PRC, preliminary)](https://pensionresearchcouncil.wharton.upenn.edu/wp-content/uploads/2026/04/NakmurinaDagostino-WP.pdf)
- [Public sector unions and municipal debt (IDEAS record)](https://ideas.repec.org/a/eee/glofin/v60y2024ics1044028324000401.html)
- [How Political Alignment Between Cities and Governors Shapes Municipal Borrowing Costs (ProMarket)](https://www.promarket.org/2025/12/12/how-political-alignment-between-cities-and-governors-shapes-municipal-borrowing-costs/)
- [Three Validation Tests of the Shor-McCarty Data](https://doi.org/10.1177/1532673x20914621)
