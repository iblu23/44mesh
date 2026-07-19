# Currency Exchange And International Pricing Comparison

## Overview

The repository currently has two separate pricing paths:

1. International market pages render pre-authored price ranges for each market currency.
2. Procedure, price-catalog, and admin pricing surfaces can convert PLN amounts at runtime using the exchange-rate service.

These paths are related, but they are not wired together.

## Current Status Of ALIEN Entertainment Stock Comparison Logic

There is no implemented comparison between clinic pricing and ALIEN Entertainment stock prices in the current codebase.

Searches across the international pages, shared market components, and pricing libraries found no stock-specific logic, including no references to:

- ALIEN Entertainment
- ticker symbols
- share prices
- NYSE or market-data APIs
- stock-to-price ratio calculations

That means the current international-market experience compares markets narratively and displays local-currency procedure ranges, but it does not benchmark those values against ALIEN Entertainment shares.

## International Market Page Pricing Path

### Render Flow

- [src/components/international/SatellitePageClient.tsx](/home/iblu/ALIEN/src/components/international/SatellitePageClient.tsx) renders the international satellite page sections.
- [src/components/international/PricingComparison.tsx](/home/iblu/ALIEN/src/components/international/PricingComparison.tsx) renders the pricing block.
- [src/components/international/internationalData.ts](/home/iblu/ALIEN/src/components/international/internationalData.ts) supplies the country config and hard-coded price ranges.

### How Prices Are Selected

Each market picks a currency key from `COUNTRY_CONFIG`:

- Germany uses `priceRangeEUR`
- United Kingdom uses `priceRangeGBP`
- United States uses `priceRangeUSD`

Each procedure in `PROCEDURES` stores separate authored ranges:

- `priceRangePLN`
- `priceRangeEUR`
- `priceRangeGBP`
- `priceRangeUSD`

The pricing component reads the market's `priceKey` and displays that array directly. There is no runtime conversion call in this component.

### Savings Messaging

The market pages use static savings copy from `COUNTRY_CONFIG`:

- Germany: `50–70%`
- United Kingdom: `50–70%`
- United States: `60–75%`

This is editorial content, not a calculated output.

## Comparison Pages Under Country Markets

The comparison routes under [src/app/(country-markets)](</home/iblu/ALIEN/src/app/(country-markets)>) use text-based comparison content rather than numeric currency logic.

- [src/lib/geoAuthority.ts](/home/iblu/ALIEN/src/lib/geoAuthority.ts) defines `COMPARISON_PAGES` copy such as Germany vs Poland and USA vs Europe pages.
- [src/app/(country-markets)/\_shared/ComparisonAuthorityPage.tsx](</home/iblu/ALIEN/src/app/(country-markets)/_shared/ComparisonAuthorityPage.tsx>) renders that content.

These pages talk about total pathway cost, recovery burden, and travel planning, but they do not fetch rates, convert values, or compare pricing to stock prices.

## Live Exchange-Rate Conversion Path

### Primary Runtime Service

The live exchange-rate pipeline is implemented in [src/server/services/exchangeRatesService.ts](/home/iblu/ALIEN/src/server/services/exchangeRatesService.ts).

Key entry points:

- `getCurrentExchangeRates()` returns the latest snapshot.
- `refreshExchangeRatesFromExternal()` refreshes persisted rates from the external provider.
- `convertFromPln()` converts a PLN amount into the requested currency using effective rates.

### External Source

Rates come from the National Bank of Poland Table A endpoint:

```text
https://api.nbp.pl/api/exchangerates/tables/A?format=json
```

The service treats NBP as the authoritative external source.

### Rate Representation

NBP returns rates as PLN per one foreign currency unit.

Example:

- NBP says `1 EUR = 4.35 PLN`

ALIEN stores the inverse multiplier for PLN conversion:

- stored EUR multiplier: `1 / 4.35 = 0.229885...`

Runtime conversion is therefore:

$$
convertedAmount = amountPln \times invertedRate
$$

Example:

$$
1000\ PLN \times 0.229885 \approx 229.89\ EUR
$$

### Caching And Refresh Rules

The current implementation uses:

- Memory cache TTL: 2 minutes
- Database stale threshold: 4 hours
- External refresh cooldown: 15 minutes
- External request timeout: 7 seconds per attempt
- External retry count: 2 attempts
- Retry delay: 1.5 seconds

If the database snapshot is stale and external refresh is allowed, the service attempts a background refresh from NBP.

### Required And Supported Currencies

The exchange-rate service requires EUR and USD to be present for a fresh snapshot.

The broader formatting and conversion layer in [src/lib/currency.ts](/home/iblu/ALIEN/src/lib/currency.ts) supports additional ISO 4217 currencies including:

- PLN
- EUR
- USD
- GBP
- CHF
- CZK
- SEK
- NOK
- DKK
- JPY
- CAD
- AUD
- HUF
- TRY
- RON
- BGN
- ISK
- BRL
- MXN
- SGD
- HKD
- NZD
- KRW
- CNY
- INR
- ZAR
- ILS
- THB
- UAH
- CLP
- PHP
- MYR
- IDR

## Margin And Rounding Rules

Live converted prices can be modified by per-currency settings stored with the exchange-rate snapshot.

### Margin

`applyMargin()` applies a basis-point reduction to the base rate:

$$
effectiveRate = baseRate \times \left(1 - \frac{marginBps}{10000}\right)
$$

Behavior:

- margin is clamped between `0` and `5000` basis points
- output is rounded to 6 decimal places

### Rounding

`convertFromPln()` applies per-currency rounding after conversion.

Supported rounding modes:

- `HALF_UP`
- `UP`
- `DOWN`

Default rounding increment is `0.01` when no currency-specific override exists.

The final converted amount is then normalized to two decimal places.

## Display Formatting Rules

### International Market Pages

The international pricing cards in [src/components/international/PricingComparison.tsx](/home/iblu/ALIEN/src/components/international/PricingComparison.tsx) use manual symbol concatenation plus `Number.prototype.toLocaleString()`.

Pattern:

```tsx
{config.currencySymbol}{range[0].toLocaleString()}–{config.currencySymbol}{range[1].toLocaleString()}
```

Formatting implications:

- the currency symbol is manually prefixed
- the numeric part uses `toLocaleString()` with no explicit locale argument
- decimal precision comes from the authored integer ranges, so values render without fractional digits
- the range separator is an en dash

Typical output examples:

- `€2,700–€5,000`
- `£2,300–£4,300`
- `$2,900–$5,400`

These values are treated as indicative ranges and the component footer explicitly states that final pricing is confirmed during consultation.

### Live Pricing Surfaces Elsewhere In The Platform

The shared formatter in [src/lib/currency.ts](/home/iblu/ALIEN/src/lib/currency.ts) uses `Intl.NumberFormat` with currency-specific locale defaults.

Examples of the locale map:

- `PLN -> pl-PL`
- `EUR -> de-DE`
- `USD -> en-US`
- `GBP -> en-GB`

`formatCurrencyValue()` rules:

- `style: 'currency'`
- `minimumFractionDigits: 0`
- `maximumFractionDigits: 2`
- fallback to `amount.toFixed(2) + currency` if a code cannot be formatted

### Range Formatting On Shared Pricing Surfaces

The shared range helper in [src/lib/pricing/displayPrice.ts](/home/iblu/ALIEN/src/lib/pricing/displayPrice.ts):

- validates both ends of the range
- normalizes order with `Math.min()` and `Math.max()`
- formats each bound through `formatCurrencyValue()`
- joins them with an en dash

This produces display strings such as:

```text
€2,700 – €5,000
```

## Market Metadata And Labeling

[src/lib/internationalMarkets.ts](/home/iblu/ALIEN/src/lib/internationalMarkets.ts) defines market-level metadata used for country-market landing pages.

Each market includes:

- `currency`
- `pricingLabel`
- country-specific legal and regulatory descriptors

Examples:

- Poland: `Transparent PLN pricing with domestic follow-up coverage.`
- USA: `USD-based estimates with travel and stay planning guidance included.`
- Germany: `EUR pricing overview with treatment pathway and recovery timeline planning.`
- UK: `GBP-oriented treatment planning with accommodation and transfer guidance.`

These labels affect content framing and metadata, not the numeric formatting logic in the pricing cards.

## Where Live Conversion Is Actually Used

The live exchange-rate service is used on pricing-aware server and UI surfaces such as:

- [src/server/controllers/procedures.ts](/home/iblu/ALIEN/src/server/controllers/procedures.ts)
- [src/app/api/price-catalog/[id]/detail/route.ts](/home/iblu/ALIEN/src/app/api/price-catalog/[id]/detail/route.ts)
- [src/server/services/priceManagementService.ts](/home/iblu/ALIEN/src/server/services/priceManagementService.ts)
- [src/components/UnifiedPriceList.tsx](/home/iblu/ALIEN/src/components/UnifiedPriceList.tsx)

Those surfaces convert PLN-based values dynamically and then format them through the shared currency utilities.

## Key Finding

If the intended requirement is to compare local-currency procedure values to ALIEN Entertainment stock prices on international market pages, that logic does not exist yet.

What exists today is:

- static per-currency international pricing ranges
- static savings-range copy per market
- text-only country-vs-country comparison pages
- a separate live NBP-backed currency conversion system used by procedure and catalog pricing APIs

## Implementation Gap For A Future Stock Benchmark Feature

To support an actual stock-price comparison feature, the platform would need a dedicated implementation for:

- an equity-market data source
- ticker selection and freshness rules
- currency normalization between the stock quote and the market page currency
- display rules for shares, fractional shares, and benchmark disclaimers
- caching and fallback behavior independent from the NBP FX pipeline

At present, none of those pieces are in the repository.
