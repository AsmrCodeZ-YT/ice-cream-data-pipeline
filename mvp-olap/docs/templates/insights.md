# Business Insights — <mart_slug>

> This file documents WHAT should be analyzed for this data mart.
> It is filled by the Business Insight Discovery agent from `schema.md` and
> generated data information. The BI SQL implementation task translates these
> insights into views in `mart.sql`. The dashboard-generation agent only
> consumes these insights and the existing Trino views.
>
> Current implementation agents must not invent business insights here.

## Purpose and Scope

Briefly describe the data mart, its business domain, and the scope of insight
discovery.

## Insight Template

Copy this block for each prioritized insight.

### Insight <N>: <Insight Name>

- **Priority:** High | Medium | Low
- **Insight name:** <short insight name>
- **Business question:** <question the insight answers>
- **Description and purpose:** <what the insight explains and why it matters>
- **Relevant KPIs and formulas:**
  - `<kpi_name>` = `<formula / aggregation>`
- **Required columns and dimensions:**
  - `<table_or_view>.<column>` — `<dimension or measure role>`
- **Analytical requirements:**
  - <filters, time windows, grouping, comparisons, ordering>
- **Recommended visualization:** <chart type and rationale>
- **Superset dashboard presentation requirements:**
  - Color preferences: <colors / palette guidance>
  - Layout guidance: <dashboard placement, order, sizing>
