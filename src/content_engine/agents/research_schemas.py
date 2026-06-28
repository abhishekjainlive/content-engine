"""Schemas for the Research agent's output — a ResearchBrief.

This is a TRUTH-and-MATERIAL artifact, not a script. It captures the verified facts, the logical
argument, the strongest honest counter-argument, and a vetted source list. Story craft (hooks,
narrative beats, copy) is deliberately the Scriptwriter stage's job and is absent here.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SourceKind = Literal["primary", "secondary"]


class VettedSource(BaseModel):
    title: str
    url: str
    kind: SourceKind = Field(description="primary = original study/data/filing; secondary = reporting on it")
    credibility: str = Field(description="what this source is and why it can be trusted")


class KeyFact(BaseModel):
    statement: str
    citation_url: str = Field(description="the source that backs this exact fact")
    source_kind: SourceKind
    verified: bool = Field(description="true only if confirmed against the cited source")
    note: str | None = Field(default=None, description="caveat, nuance, or conflict if any")


class StatCheck(BaseModel):
    """Verification of the headline statistic at its PRIMARY source."""

    statistic: str = Field(description="the headline number/claim being verified")
    primary_source_title: str
    primary_source_url: str
    verified: bool
    what_primary_says: str = Field(description="the exact finding per the primary source, in context")


class ArgumentSpine(BaseModel):
    """The LOGICAL spine: claim -> evidence -> mechanism -> counter -> implication. Logic, not drama."""

    claim: str
    evidence: list[str] = Field(description="the load-bearing evidence points for the claim")
    mechanism: str = Field(description="WHY the claim holds — the underlying causal explanation")
    counter_argument: str = Field(description="the strongest objection, stated fairly")
    implication: str = Field(description="the 'so what' — what follows if the claim is true")


class CounterPoint(BaseModel):
    statement: str = Field(description="the single strongest counter-argument to our thesis")
    rebuttal: str = Field(description="our honest, evidence-based response")
    residual_risk: str | None = Field(default=None, description="what remains uncertain after rebuttal")


class CompanyExample(BaseModel):
    company: str
    takeaway: str = Field(description="the concrete, on-thesis lesson from this example")
    citation_url: str


class VerificationFlag(BaseModel):
    claim: str
    issue: Literal["unverified", "sources_conflict"]
    detail: str


class ResearchBrief(BaseModel):
    idea_topic: str
    sharpened_thesis: str = Field(description="one sharp, defensible argument — refined from the idea")
    mental_model: str = Field(description="the reusable framework the viewer keeps")
    headline_stat_check: StatCheck
    argument_spine: ArgumentSpine
    key_facts: list[KeyFact]
    company_examples: list[CompanyExample]
    strongest_counterargument: CounterPoint
    sources: list[VettedSource]
    caveats: list[VerificationFlag] = Field(
        default_factory=list, description="claims we could not verify or where sources conflict"
    )
