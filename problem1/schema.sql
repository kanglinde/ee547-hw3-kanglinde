DROP TABLE IF EXISTS line_stops;
DROP TABLE IF EXISTS stop_events;
DROP TABLE IF EXISTS trips;
DROP TABLE IF EXISTS lines;
DROP TABLE IF EXISTS stops;

CREATE TABLE lines (
   -- line_name, vehicle_type
   line_name VARCHAR PRIMARY KEY,
   vehicle_type VARCHAR CHECK (vehicle_type IN ('rail', 'bus'))
);

CREATE TABLE stops (
   -- stop_name, latitude, longtitude
   stop_name VARCHAR PRIMARY KEY,
   latitude DOUBLE PRECISION,
   longitude DOUBLE PRECISION
);

CREATE TABLE line_stops (
   -- line_name, stop_name, sequence, time_offset
   id SERIAL PRIMARY KEY,
   line_name VARCHAR NOT NULL, 
   stop_name VARCHAR NOT NULL,
   seq INTEGER CHECK (seq > 0),
   t_offset INTEGER CHECK (t_offset >= 0),
   FOREIGN KEY (line_name) REFERENCES lines (line_name),
   FOREIGN KEY (stop_name) REFERENCES stops (stop_name)
);

CREATE TABLE trips (
   -- trip_id, line_name, scheduled, vehicle_id
   trip_id VARCHAR PRIMARY KEY,
   line_name VARCHAR NOT NULL,
   scheduled TIMESTAMP,
   vehicle_id VARCHAR,
   FOREIGN KEY (line_name) REFERENCES lines (line_name)
);

CREATE TABLE stop_events (
   -- trip_id, stop_name, scheduled, actual, passengers_on, passengers_off
   id SERIAL PRIMARY KEY,
   trip_id VARCHAR NOT NULL,
   stop_name VARCHAR NOT NULL,
   scheduled TIMESTAMP,
   actual TIMESTAMP,
   passengers_on INTEGER CHECK (passengers_on >= 0),
   passengers_off INTEGER CHECK (passengers_off >= 0),
   FOREIGN KEY (trip_id) REFERENCES trips (trip_id),
   FOREIGN KEY (stop_name) REFERENCES stops (stop_name)
);