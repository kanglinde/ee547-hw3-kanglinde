import sys
import argparse
import json
import csv
import psycopg2
from datetime import datetime

def convert_to_date(date_string):
    date_pattern = "%Y-%m-%d %H:%M:%S"
    date_obj = datetime.strptime(date_string, date_pattern)
    return date_obj

def parse_arg():
    required_args = ["host", "dbname", "user", "password", "datadir"]
    parser = argparse.ArgumentParser()
    for flag in required_args:
        parser.add_argument(f"--{flag}", required=True)
    return parser.parse_args()

def read_file(datadir):
    data = {
        'line_stops': [],
        'lines': [],
        'stops': [],
        'stop_events': [],
        'trips': [],
    }
    try:
        input = 'stops'
        with open(f"{datadir}/{input}.csv", 'r') as file:
            reader = csv.reader(file)
            next(reader, None)  # skip header line
            for row in reader: 
                row[1] = float(row[1])
                row[2] = float(row[2])
                data[input].append(row)

        input = 'lines'
        with open(f"{datadir}/{input}.csv", 'r') as file:
            reader = csv.reader(file)
            next(reader, None)  # skip header line
            for row in reader: 
                data[input].append(row)

        input = 'trips'
        with open(f"{datadir}/{input}.csv", 'r') as file:
            reader = csv.reader(file)
            next(reader, None)  # skip header line
            for row in reader:
                row[2] = convert_to_date(row[2])
                data[input].append(row)
        
        input = 'line_stops'
        with open(f"{datadir}/{input}.csv", 'r') as file:
            reader = csv.reader(file)
            next(reader, None)  # skip header line
            for row in reader:
                row[2] = int(row[2])
                row[3] = int(row[3])
                data[input].append(row)

        input = 'stop_events'
        with open(f"{datadir}/{input}.csv", 'r') as file:
            reader = csv.reader(file)
            next(reader, None)  # skip header line
            for row in reader:
                row[2] = convert_to_date(row[2])
                row[3] = convert_to_date(row[3])
                row[4] = int(row[4])
                row[5] = int(row[5])
                data[input].append(row)
    except Exception as e:
        print(str(e))
        sys.exit(1)
    return data

def connect_db(args):
    try:
        conn = psycopg2.connect(
            dbname = args.dbname,
            user = args.user,
            password = args.password,
            host = args.host,
            port = '5432'
        )
        print(f"Connected to {args.dbname}@{args.host}", flush=True)
    except Exception as e:
        print(str(e))
        sys.exit(1)
    return conn

def create_schema(conn):
    cur = conn.cursor()
    try:
        schema = 'schema.sql'
        with open(schema, 'r') as file:
            sql = file.read()
        print("Creating schema...", flush=True)
        cur.execute(sql)
        conn.commit()
        print("Tables created: lines, stops, line_stops, trips, stop_events", flush=True)
    except Exception as e:
        print(str(e))
        sys.exit(1)
    finally:
        cur.close()

def load_data(conn, data):
    cur = conn.cursor()

    data_list = {
        "lines": "line_name, vehicle_type",
        "stops": "stop_name, latitude, longitude",
        "line_stops": "line_name, stop_name, seq, t_offset",
        "trips": "trip_id, line_name, scheduled, vehicle_id",
        "stop_events": "trip_id, stop_name, scheduled, actual, passengers_on, passengers_off"
    }

    for table in data_list:
        print(f"Loading data/{table}.csv... {len(data[table])} rows")
        s_string = '%s' + ',%s' * data_list[table].count(',')
        query = f"INSERT INTO {table} ({data_list[table]}) VALUES ({s_string});"
        cur.executemany(query, data[table])
        conn.commit()

    cur.close()

def main():
    # host, dbname, user, password, datadir
    args = parse_arg()

    # connect to db
    conn = connect_db(args)

    # create schema
    create_schema(conn)

    # line_stops, lines, stops, stop_events, trips
    data = read_file(args.datadir)

    # load data to db
    load_data(conn, data)

    # close connection
    conn.close()

if __name__ == "__main__":
    main()