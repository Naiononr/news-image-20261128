# The Daily World — Saturday 28 November 2026

[![make.fun bounty](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128)
[![rank](https://make.fun/badge/news-image-20261128/Naiononr/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128)
[![reward](https://make.fun/badge/news-image-20261128/Naiononr/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128)

A one-page newspaper front page that sums up the world news of **Saturday 28 November 2026** in a single image.

## Stories pictured

- **Lead — Myanmar:** A military airstrike hit a school in a rebel-held village in central Magway region, killing at least 30 people, including an infant and several schoolchildren, witnesses and the opposition said. Reported Saturday by Reuters.
- **Afghanistan:** An explosion at a depot storing mining explosives beside a middle school in Asadabad, Kunar, killed seven students and injured up to 99 people; officials blamed negligence at the depot. (Reuters)
- **Ukraine — Russia:** Russia said its air defences shot down 1,246 Ukrainian drones overnight, more than 400 of them headed for Moscow; Kyiv offered a Black Sea ceasefire to let food exports flow. (Reuters)
- **Taiwan:** Voters in 22 cities and counties cast ballots in local elections and a referendum on nuclear power, as China sent 33 warplanes and eight warships around the island.
- **Australia:** The conservatives won a landslide in Victoria's state election, ending 12 years of Labor rule; Liberal leader Jess Wilson is set to become the state's first popularly elected female premier.
- **Kenya:** A court in Mombasa found doomsday cult leader Paul Mackenzie guilty of the manslaughter of 123 followers he told to fast to death in Shakahola forest.
- **Ticker:** Germany passed a record 556 billion euro budget for 2027; Saudi Arabia stopped a Houthi missile over Riyadh; Spain votes Sunday in a snap election.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (1024×1024 PNG, under 1 MiB)
```

The program uses only the Python standard library, needs no network, and draws the whole front page itself — a hand-written PNG encoder, an embedded 5×7 bitmap font, and flat pictograms for each story — so repeated runs produce identical output.
