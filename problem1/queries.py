import argparse
import sys
import psycopg2
import json
import datetime
from decimal import Decimal

def parse_arg():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", choices=[f"Q{i}" for i in range(1,11)])
    parser.add_argument("--dbname", required=True)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--format", choices=["json"], default="json")
    args = parser.parse_args()
    if args.all == False and args.query is None:
        print("queries.py: error: expected --query or --all")
        sys.exit(1)
    return args

def connect_db(args):
    args.user = "transit"
    args.password = "transit123"
    args.host = "db"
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

def exec_query(conn, query):
    # query
    cur = conn.cursor()
    cur.execute(query['query'])
    result = [list(item) for item in cur.fetchall()]
    cur.close()
    # convert any datetime obj(json incompatible) to str
    for i in range(len(result)):
        for j in range(len(result[i])):
            if isinstance(result[i][j], datetime.date):
                result[i][j] = result[i][j].strftime("%Y-%m-%d %H:%M:%S")
            elif isinstance(result[i][j], Decimal):
                result[i][j] = float(result[i][j])
    # format result
    return {
        "query": query['id'],
        "description": query['description'],
        "results": [dict(zip(query['headers'], row)) for row in result],
        "count": len(result)
    }

def add_queries():
    queries = {}

    queries["Q1"] = {
        "id": "Q1", 
        "headers": ["stop_name", "sequence", "time_offset"], 
        "description": "List all stops on Route 20 in order",
        "query": """
            SELECT
                s.stop_name,
                ls.seq,
                ls.t_offset
            FROM
                line_stops ls
            JOIN
                lines l ON ls.line_name = l.line_name
            JOIN
                stops s ON ls.stop_name = s.stop_name
            WHERE
                l.line_name = 'Route 20'
            ORDER BY
                ls.seq;
        """
    }

    queries["Q2"] = {
        "id": "Q2",
        "headers": ["trip_id", "line_name", "scheduled_departure"],
        "description": "Trips during morning rush (7-9 AM)",
        "query": """
            SELECT
                trip_id,
                line_name,
                scheduled
            FROM
                trips
            WHERE
                EXTRACT(HOUR FROM scheduled) >= 7 AND EXTRACT(HOUR FROM scheduled) < 9;
        """
    }

    queries["Q3"] = {
        "id": "Q3",
        "headers": ["stop_name", "line_count"],
        "description": "Transfer stops (stops on 2+ routes)",
        "query": """
            SELECT
                stop_name,
                COUNT(DISTINCT line_name) AS line_count
            FROM
                line_stops
            GROUP BY
                stop_name
            HAVING
                COUNT(DISTINCT line_name) >= 2
            ORDER BY
                line_count DESC,
                stop_name ASC;
        """
    }

    queries["Q4"] = {
        "id": "Q4",
        "headers": ["stop_name", "sequence"],
        "description": "Complete route for trip T0001",
        "query": """
            SELECT
                s.stop_name,
                ls.seq AS sequence
            FROM
                trips t
            JOIN
                line_stops ls ON t.line_name = ls.line_name
            JOIN
                stops s ON ls.stop_name = s.stop_name
            WHERE
                t.trip_id = 'T0001'
            ORDER BY
                ls.seq ASC;
        """
    }

    queries["Q5"] = {
        "id": "Q5",
        "headers": ["line_name"],
        "description": "Routes serving both Wilshire / Veteran and Le Conte / Broxton",
        "query": """
            SELECT DISTINCT
                line_name
            FROM
                line_stops
            WHERE
                stop_name = 'Wilshire / Veteran'
                AND line_name IN (
                    SELECT
                        line_name
                    FROM
                        line_stops
                    WHERE
                        stop_name = 'Le Conte / Broxton'
                );
        """
    }

    queries["Q6"] = {
        "id": "Q6",
        "headers": ["line_name", "avg_passengers"],
        "description": "Average ridership by line",
        "query": """
            WITH TripTotalPassengers AS (
                SELECT
                    se.trip_id,
                    t.line_name,
                    SUM(se.passengers_on) AS total_passengers_per_trip
                FROM
                    stop_events se
                JOIN
                    trips t ON se.trip_id = t.trip_id
                GROUP BY
                    se.trip_id, t.line_name
            )
            SELECT
                line_name,
                AVG(total_passengers_per_trip) AS avg_passengers
            FROM
                TripTotalPassengers
            GROUP BY
                line_name
            ORDER BY
                avg_passengers DESC;
        """
    }

    queries["Q7"] = {
        "id": "Q7",
        "headers": ["stop_name", "total_activity"],
        "description": "Top 10 busiest stops",
        "query": """
            SELECT
                stop_name,
                SUM(passengers_on + passengers_off) AS total_activity
            FROM
                stop_events
            GROUP BY
                stop_name
            ORDER BY
                total_activity DESC
            LIMIT 10;
        """
    }

    queries["Q8"] = {
        "id": "Q8",
        "headers": ["line_name", "delay_count"],
        "description": "Count delays by line (>2 min late)",
        "query": """
            SELECT
                t.line_name,
                COUNT(se.id) AS delay_count
            FROM
                stop_events se
            JOIN
                trips t ON se.trip_id = t.trip_id
            WHERE
                se.actual > se.scheduled
                AND EXTRACT(EPOCH FROM (se.actual - se.scheduled)) > 120
            GROUP BY
                t.line_name
            ORDER BY
                delay_count DESC;
        """
    }

    queries["Q9"] = {
        "id": "Q9",
        "headers": ["trip_id", "delayed_stop_count"],
        "description": "Trips with 3+ delayed stops (>2 min late)",
        "query": """
            SELECT
                trip_id,
                COUNT(id) AS delayed_stop_count
            FROM
                stop_events
            WHERE
                actual > scheduled
                AND EXTRACT(EPOCH FROM (actual - scheduled)) > 120
            GROUP BY
                trip_id
            HAVING
                COUNT(id) >= 3
            ORDER BY
                delayed_stop_count DESC;
        """
    }

    queries["Q10"] = {
        "id": "Q10",
        "headers": ["stop_name", "total_boardings"],
        "description": "Stops with above-average ridership",
        "query": """
            WITH StopBoardings AS (
                SELECT
                    stop_name,
                    SUM(passengers_on) AS total_boardings
                FROM
                    stop_events
                GROUP BY
                    stop_name
            ),
            OverallAverage AS (
                SELECT
                    AVG(total_boardings) AS avg_boardings_per_stop
                FROM
                    StopBoardings
            )
            SELECT
                sb.stop_name,
                sb.total_boardings
            FROM
                StopBoardings sb
            JOIN
                OverallAverage oa ON TRUE -- Cross Join: join every stop to the single average value
            WHERE
                sb.total_boardings > oa.avg_boardings_per_stop
            ORDER BY
                sb.total_boardings DESC;
        """
    }

    return queries

def print_output(output, format):
    if format == "json":
        print(json.dumps(output, indent=2))

def main():
    # query/all, dbname
    args = parse_arg()

    # connect to db
    conn = connect_db(args)

    # define queries
    queries = add_queries()
    
    # query db
    if args.all == True:
        for q in queries:
            output = exec_query(conn, queries[q])
            print_output(output, args.format)
    else:
        output = exec_query(conn, queries[args.query])
        print_output(output, args.format)

    # close connection
    conn.close()

if __name__ == "__main__":
    main()