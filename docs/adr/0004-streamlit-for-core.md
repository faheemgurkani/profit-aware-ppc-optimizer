# ADR-0004: Streamlit for the course prototype; FastAPI + Next.js deferred

- **Status:** accepted
- **Date:** 2026-12-02

## Context
SE-807 §7 proposes Streamlit and Plotly. The research proposal suggests FastAPI, PostgreSQL and Next.js for a full platform. There are about 4 weeks.

## Decision
The core prototype is **Streamlit + Plotly** reading parquet outputs. The web platform is extension **E5**.

## Consequences
Fast to build, and Python-only. The core package stays UI-agnostic, so E5 can wrap it later without rewrites.
