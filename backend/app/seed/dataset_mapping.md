# Official Dataset Field Mapping

Source archive: `twiggy_genie_v1.zip` → extracted to `data/original/`.

Primary import source: JSON (`restaurants.json`, `dishes.json`) with CSV fallback (`restaurants.csv`, `dishes.csv`). Never imports both representations simultaneously.

## Restaurants → `restaurants` table

| Database Column | Accepted Source Field Names | Notes |
|---|---|---|
| `id` | `id`, `restaurant_id` | Preserved verbatim (primary key) |
| `name` | `name` | Required |
| `description` | `description` | Treated as untrusted plain text in AI prompts |
| `city` | `city` | Required, indexed |
| `cuisine` | `cuisine`, `cuisines` | Arrays joined with `, ` |
| `rating` | `rating` | Float, nullable |
| `avg_price` | `avg_price`, `average_cost`, `price_for_two`, `cost_for_two` | Float, nullable |
| `opening_hours` | `opening_hours`, `hours` | Preserved verbatim |
| `is_open` | `is_open`, `open`, `status` | Parsed conservatively |
| `travel_time_minutes` | `travel_time_minutes`, `travel_time`, `delivery_time_mins`, `delivery_time` | Used for ETA = prep + travel |
| `delivery_fee` | `delivery_fee` | Defaults to `0.0` if omitted |
| `delivery_information` | `delivery_information` | Raw dict when present |
| `dietary_options` | `dietary_options`, `diet_options` | Parsed list or `NULL` |
| `raw_metadata` | Any unmapped source keys | Preserves all original fields without loss |

## Dishes → `dishes` table

| Database Column | Accepted Source Field Names | Notes |
|---|---|---|
| `id` | `id`, `dish_id` | Preserved verbatim (primary key) |
| `restaurant_id` | `restaurant_id` | Foreign key → `restaurants.id` |
| `name` | `name` | Required |
| `description` | `description` | Treated as untrusted plain text in AI prompts |
| `category` | `category` | Optional |
| `price` | `price` | Float, required |
| `ingredients` | `ingredients` | `NULL` means unknown (**never** treated as safe) |
| `dietary_type` | `dietary_type`, `diet`, `dietary`, `food_type`, `veg_type`, `is_veg` | Normalized to `veg`, `jain`, `eggetarian`, `nonveg`, or `NULL` |
| `is_jain_friendly` | `is_jain_friendly`, `is_jain`, `jain_friendly` | `NULL` means unknown |
| `allergens` | `allergens` | `NULL` means unknown (**never** treated as safe) |
| `preparation_time_minutes` | `preparation_time_minutes`, `prep_time_mins`, `prep_time`, `preparation_time` | Used for ETA = prep + travel |
| `is_available` | `is_available`, `available` | Defaults to `true` |
| `raw_metadata` | Any unmapped source keys | Preserves all original fields without loss |
