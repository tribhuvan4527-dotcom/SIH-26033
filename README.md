# Smart India Hackathon Workshop

**Date:** 24/11/26 · **Reference Number:** 26012417 · **Name:** A. Tribhuvan

## Problem Title
SIH 26033: Multiple intermediaries reduce farmers' earnings and increase consumer prices.

**Organization:** Ministry of Consumer Affairs, Food & Public Distribution
**Theme:** Agriculture, FoodTech & Rural Development

## Problem Description
Multiple intermediaries reduce the share of the final price received by farmers while increasing the price paid by consumers. Small farmers also struggle to reach enough buyers and arrange affordable transport. The portal should connect farmers/FPOs directly with consumers and bulk buyers, provide logistics support, and use AI for demand forecasting and route optimization.

## Proposed Solution – AgroLink
A working prototype (this repository) of a direct farmer-to-buyer marketplace with gamified engagement:

| # | Feature | Where in code |
|---|---------|---------------|
| 1 | Farmers create listings (crop, quantity, grade, price, pickup location on map) | `market/views.py → listing_new` |
| 2 | Buyers browse/search listings and place individual orders | `home`, `detail` |
| 3 | **Group orders:** nearby buyers pool demand; when the target kg is reached everyone gets 5% off | `models.Listing.group_unlocked` |
| 4 | **Logistics module:** groups orders into vehicle trips and plans a nearest-neighbour route; shows km saved vs separate deliveries | `services.plan_routes` |
| 5 | **Price assistant:** suggested range with the factors used | `services.suggest_price` |
| 6 | **Demand assistant:** next-week demand estimate from order history | `services.forecast_demand` |
| 7 | **Gamification:** points, badges (Seedling → Sprout → Harvester → Agri Champion), leaderboard, group-target progress bars | `services.award`, `leaderboard` |
| 8 | Tamil + English navigation | `templates/market/base.html` |

**Points:** create listing +10 · place order +10 · unlock group discount (buyer +15, farmer +20).

## Architecture Diagram
![Architecture](docs/architecture.svg)

```mermaid
flowchart TD
  F[Farmers / FPOs] --> UI
  B[Buyers: households, hotels, shops] --> UI
  UI["Bilingual Web UI (HTML/CSS/JS + Leaflet)"] <--> APP
  subgraph APP["Django backend"]
    L[Listings & Orders] --- G[Group-order engine]
    G --- R[Logistics & route planner]
    P[Price assistant] --- D[Demand assistant]
    D --- GM[Gamification]
  end
  APP <--> DB[(SQLite → PostgreSQL)]
  APP <--> OSM[OpenStreetMap]
```

## Technical Approach
**Stack:** Python 3 + Django · HTML, CSS, JavaScript · Leaflet + OpenStreetMap · SQLite (prototype) → PostgreSQL (deployment) · Git/GitHub.
Prototype analytics use pure-Python statistics (percentiles, damped-trend forecast, haversine routing); pandas and scikit-learn are the planned upgrade once real order data exists.

**Methodology**
1. *Requirements & data model* – Listing, Order, Profile.
2. *Core marketplace* – listings, search, ordering, validation of available quantity.
3. *Group buying & gamification* – discount threshold, points, badges.
4. *Logistics & AI assistants* – capacity-based trip grouping, route plan, price range, demand forecast.
5. *Testing* – automated tests in `market/tests.py` (`python manage.py test`).
6. *Pilot* – one FPO and one local market; collect real prices/orders to train ML models.
7. *Deploy* – PostgreSQL, HTTPS, UPI payment and SMS integration.

## Run the Prototype
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # demo users: ravi (farmer), anita (buyer); password demo1234
python manage.py test
python manage.py runserver      # http://127.0.0.1:8000
```

## Feasibility and Viability
- **Technical & economic:** built entirely on free tools (Django, OSM, SQLite/PostgreSQL); the prototype runs on one low-cost server.
- **Operational:** Tamil + English interface; onboarding through FPOs.
- **Financial:** removing intermediaries lets farmers keep a larger share; revenue can come from a small service fee on delivered orders.
- **Social & market:** serves farmers, households, local shops, hotels and supermarkets.
- **Environmental:** group orders and shared trips cut delivery kilometres (the route planner reports km saved).

| Challenge / risk | Strategy to overcome |
|---|---|
| Low digital literacy among farmers | Tamil-first UI, FPO-assisted onboarding, later voice/IVR and WhatsApp listing |
| Cold start (few buyers/sellers) | Pilot with one FPO and one local market; gamified rewards for early users |
| Produce quality/grade disputes | Standard grade definitions (A/B/C), ratings and photos |
| Last-mile logistics cost and cold chain | Pool orders into shared trips; partner with local transporters; target nearby buyers first |
| Payment trust and defaults | Pay-on-delivery first; UPI escrow later |
| Poor price/demand data early on | Show ranges with factors, label as suggestions, retrain as data grows |
| Connectivity in rural areas | Lightweight pages, SMS notifications, offline-friendly forms (future) |

## Impact and Benefits
- **Economic:** farmers keep a bigger share of the sale price; consumers pay less through direct sales and group discounts; transport costs fall through shared deliveries.
- **Social:** better market access for small farmers and FPOs; households, hotels and shops get a direct supply; gamification builds community participation.
- **Environmental:** fewer delivery trips and lower fuel use; better demand planning reduces food waste.

## Research and References
1. National Agriculture Market (e-NAM) – Ministry of Agriculture and Farmers Welfare, Government of India. e-NAM Operational Guidelines.
2. Strengthening of Agricultural Marketing – Press Information Bureau, Government of India.
