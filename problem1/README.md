Schema Decisions

-   For lines, stops, and trips tables, natural keys are used since they all have at least one unique natural key and natural keys compared to surrogate keys are more readable. For tables including line_stops and stop_events where unique natural key doesn't exist, I has use serial/surrogate key.

Constraints

-   I added a CHECK to vehicle_type to make it only accept values between 'rail' and 'bus.' I also added CHECK for multiple integer-type data including time_offset, passengers_on, passengers_off, and sequence where the input cannot be negative.

Complex Query

-   To me, I think the last query is the hardest/most complex, because it involves splitting the problem into multiple small steps in order to solve it, which I've never practiced before.

Foreign Keys

-   An example would be if I enter a random/invalid/non-exist line_name to trips table, an error should be raised otherwise we're assigning a trip to an invalid line/route which would then establish an invalid relationship and cause database malfunction.

When Relational: Why is SQL good for this domain?

-   Because its structure and functionality are built directly upon the theoretical foundations of the relational model, which makes it naturally more efficient to handle relational databse structures.
