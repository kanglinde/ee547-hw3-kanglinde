import sys
import argparse
import json
import boto3
from botocore.exceptions import ClientError
from boto3.dynamodb.conditions import Key
import time

def parse_arg():
    try:
        parser = argparse.ArgumentParser(exit_on_error=False)
        parser.add_argument('param1', choices=['recent', 'author', 'get', 'daterange', 'keyword'])
        parser.add_argument('param2')
        parser.add_argument('--limit', type=int, default=20)
        parser.add_argument('--table', required=True)
        parser.add_argument('start_date', nargs='?', default=None)
        parser.add_argument('end_date', nargs='?', default=None)
        return parser.parse_args()
    except Exception:
        return None

def query_recent_in_category(table, category, limit):
    try:
        response = table.query(
            KeyConditionExpression=Key('PK').eq(f'CATEGORY#{category}'),
            ScanIndexForward=False,
            Limit=limit
        )
        return response['Items']
    except Exception:
        return {}
    
def query_papers_by_author(table, author):
    try:
        response = table.query(
            IndexName='AuthorIndex',
            KeyConditionExpression=Key('GSI1PK').eq(f'{author}')
        )
        return response['Items']
    except Exception:
        return {}
    
def get_paper_by_id(table, arxiv_id):
    try:
        response = table.query(
            IndexName='PaperIdIndex',
            KeyConditionExpression=Key('GSI2PK').eq(f'{arxiv_id}')
        )
        return response['Items'][0]
    except Exception:
        return {}
    
def query_papers_in_date_range(table, category, start_date, end_date):
    try:
        response = table.query(
            KeyConditionExpression=(
                Key('PK').eq(f'CATEGORY#{category}') &
                Key('SK').between(f'{start_date}#', f'{end_date}#zzzzzzz')
            )
        )
        return response['Items']
    except Exception:
        return {}

def query_papers_by_keyword(table, keyword, limit):
    try:
        response = table.query(
            IndexName='KeywordIndex',
            KeyConditionExpression=Key('GSI3PK').eq(f'{keyword.lower()}'),
            ScanIndexForward=False,
            Limit=limit
        )
        return response['Items']
    except Exception:
        return {}

def main():
    start_time = time.time()
    result = {}

    args = parse_arg()
    if args is None:
        print(json.dumps(result, indent=2))
        return

    try:
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        table = dynamodb.Table(args.table)
    except Exception:
        print(json.dumps(result, indent=2))
        return

    if args.param1 == 'recent':
        result['query_type'] = "recent_in_category"
        result['parameters'] = {
            'category': args.param2,
            'limit': args.limit
        }
        result['results'] = query_recent_in_category(table, args.param2, args.limit)
        result['count'] = len(result['results'])

    elif args.param1 == 'author':
        result['query_type'] = "papers_by_author"
        result['parameters'] = {
            'author': args.param2
        }
        result['results'] = query_papers_by_author(table, args.param2)
        result['count'] = len(result['results'])

    elif args.param1 == 'get':
        result['query_type'] = "paper_by_id"
        result['parameters'] = {
            'arxiv_id': args.param2
        }
        result['results'] = get_paper_by_id(table, args.param2)
        result['count'] = len(result['results'])

    elif args.param1 == 'daterange':
        result['query_type'] = "papers_in_date_range"
        result['parameters'] = {
            'category': args.param2,
            'start_date': args.start_date,
            'end_date': args.end_date
        }
        result['results'] = query_papers_in_date_range(table, args.param2, args.start_date, args.end_date)
        result['count'] = len(result['results'])

    elif args.param1 == 'keyword':
        result['query_type'] = "papers_by_keyword"
        result['parameters'] = {
            'keyword': args.param2,
            'limit': args.limit
        }
        result['results'] = query_papers_by_keyword(table, args.param2, args.limit)
        result['count'] = len(result['results'])
    
    result['execution_time'] = time.time() - start_time
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()