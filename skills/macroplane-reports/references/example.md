# Check a draft report before publishing it

All names and figures here are synthetic.

## Request

> I drafted a report on Northwind Components and want to publish it for the team. Check it first.

The draft is in [document.json](document.json). It has six sections: a view, a consensus strip, a peer table from a recipe, a revenue chart, the owner's position and a risks section.

## Run the checker

The report will be read by people other than the owner, so pass `--readers`.

```sh
python3 scripts/report_preflight.py references/document.json --readers
```

The command exits 1 because it found errors. The summary reads:

```json
{
  "sections": {
    "top_level": 6,
    "total": 5
  },
  "refresh_budget": {
    "recipe_backed_used": 3,
    "recipe_backed_limit": 12,
    "portfolio_used": 1,
    "portfolio_limit": 32
  },
  "counts": {
    "error": 2,
    "warning": 4,
    "info": 1
  }
}
```

| Severity | Rule | Section | Finding |
| --- | --- | --- | --- |
| warning | `unsourced-figure` | view | paragraph 2 states a figure with no citation handle, link or source line |
| info | `relative-date` | view | paragraph 2 uses 'last quarter'; give a date |
| warning | `recipe-syntax` | peers | recipes run synchronously in a read-only sandbox; await, fetch, require and import are unavailable |
| error | `section-id-duplicate` | kpis | id is used more than once |
| error | `data-source-range` | kpis | range must be one of ['1Y', '3Y', '5Y', 'ALL'] |
| warning | `portfolio-private` | book | portfolio sections are withheld from published and shared-link readers |
| warning | `closing-section` | document | the last section should state method, limits and the disclaimer once |

## Model answer

The draft cannot be saved as it is, and three more things would mislead readers after it was.

**Blocks saving**

- Two sections share the id `kpis`. Six sections were written and the server would see five distinct ids. Rename the chart to `revenue`.
- The revenue chart asks for a `10Y` range. The accepted ranges are `1Y`, `3Y`, `5Y` and `ALL`.

**Would break or mislead**

- The peer recipe uses `await`. Recipes run synchronously, so it fails on the first refresh. Remove `await`.
- "Our position" reads the owner's portfolio. Published and shared-link readers get a placeholder, so the team would see an empty section. Either keep the report private or replace it with a statement of the position written as text.
- The second paragraph of the view says revenue grew 18% and gross margin reached 41%, with no citation and with "last quarter" in place of a date. The revenue chart already carries those figures live. Cut the numbers from the prose and say what the chart shows, or name the fiscal quarter and cite the filing.
- The report ends on risks. Add a closing section that states how the figures were produced, what they leave out and the disclaimer, once.

**Fine as written**

- The risks paragraph quotes 35% and 12% next to a filing link, so it is not flagged. The 12% is arithmetic on the filed figure: a third of 35% is 11.7%.
- Three of the twelve recipe-backed sections a refresh can run are in use.

After the fixes, save the document, run a full refresh and read its `errors` before publishing. The checker proves the document is well formed. It does not prove the sections return data.

## Check the arithmetic

- Sections: 6 written, 2 share an id, so 5 distinct ids.
- Recipe-backed: the consensus strip, the peer recipe and the revenue chart make 3 of 12. The position is a portfolio section, counted separately as 1 of 32. The view and risks are static.
- Findings: 2 errors (duplicate id, range), 4 warnings (unsourced figure, recipe syntax, private portfolio section, closing section) and 1 note (relative date) make 7.
- Customer cut: 35% × 1/3 = 11.7%, which the draft rounds to "about 12%".
