# First Bloom

**Which industry takes up AI next?**

**Short answer:** software, professional services, and banks. They have the most firms planning to use AI, and firms mostly do what they plan. Over six months an industry's plan missed by 1.5 points on average. Guessing "no change" missed by 4.2 points. Factories are the one to watch: they went from 12% to 23% in ten months, the biggest rise of 17 industries.

**[Walk into the orchard](https://harshpaswanpro.github.io/first-bloom/)** · [Memo](memo.md) · [Every number](https://harshpaswanpro.github.io/first-bloom/evidence.html) · [Excel outlook](outputs/industry_outlook.xlsx)

![Choose three trees, watch six months of blossom open, then try following the plans](assets/tour.webp)

Every tree is an industry. A white blossom is 1 in 100 firms using AI. A pink bud is 1 in 100 planning to. Choose three trees, then watch what really happened between spring and autumn 2026.

## Results

![Firms said how much AI they would use, and six months later they were close](assets/findings.png)

The outlook for March to June 2027, top five of 17 industries:

| Industry | Use AI now | Plan to in six months | Likely range |
| --- | --- | --- | --- |
| Software and media | 48% | **51%** | 49% to 54% |
| Professional services | 42% | **46%** | 45% to 50% |
| Banks and insurance | 39% | **45%** | 44% to 48% |
| Schools and training | 39% | **43%** | 42% to 47% |
| Property and rentals | 31% | **36%** | 34% to 39% |

The data is 28 rounds of a US Census Bureau business survey, from 17 November 2025 to 13 December 2026.

- **Following the planners works.** I chose three industries at ten start dates. The three with the most planners rose 6.5 points in six months. The average industry rose 4.2 points. Choosing this way beat 97% of all possible trios.
- **Undecided firms are not next.** The three industries with the most "do not know" answers rose only 3.4 points.
- **Lately firms do more than they plan.** In the latest check, 13 of 17 industries ended above their plan.
- **Most of the value is the overall rise.** Taking today's figure and adding the national planned rise missed by 1.7 points, almost as good as each industry's own plan.

## How it works

1. Read the survey's official Excel files and keep two questions: do you use AI now, and will you in six months?
2. Average six rounds at a time, because one round is noisy.
3. Compare each plan with what the same industry reported six months later.
4. Compare that with two simple guesses: "no change", and "everyone rises with the country".
5. Turn past misses into a likely range, and write an Excel outlook where you can add your own number of target firms.

## Run it

```
pip install -e ".[dev]"
firstbloom outlook              # where each industry should be in six months
firstbloom test 31 51 61        # check your own three industries on past rounds
firstbloom report               # rebuild results, chart, Excel file and pages
pytest
```

To use newer data, download `National.xlsx`, `Sector.xlsx` and `Subsector.xlsx` from the link below into one folder and run `firstbloom prepare <folder>`.

To run it in Docker: `docker build -t first-bloom .` then `docker run first-bloom outlook`. I have not tested the Docker image on my own computer.

## What is inside

| Path | What it is |
| --- | --- |
| `src/firstbloom/` | Reading the survey, the outlook and its test, the Excel file, the pages |
| `data/ai_answers.csv` | The two AI questions, one row per answer |
| `outputs/` | Results as CSV and JSON, and the Excel outlook with live formulas |
| `docs/` | The orchard and the evidence page |
| `memo.md` | The recommendation, the risks and the next step |
| `config.yml` | Every setting |
| `tests/` | Tests, run on every push |

## Limits

- The survey counts firms, not money. A high share does not always mean a bigger market.
- Using AI can mean one person trying one tool.
- The ten start dates overlap, so they are closer to two separate tests than ten. All of them fall in one year of fast growth.
- The bureau withheld 3,213 of the 12,760 answers I read.
- The "do not know" share jumped when the survey added questions during 2026, so its history is less steady.
- These are US firms. India needs its own survey.

## Credits

Data: [Business Trends and Outlook Survey](https://www.census.gov/hfp/btos/data_downloads), US Census Bureau. The survey now says "Super Intelligence" where it used to say "Artificial Intelligence". This project says AI. Not linked to the Census Bureau. Code: MIT. The 3D orchard is written by hand in WebGL2, with no libraries. Built by Harsh Paswan with AI assistance.
