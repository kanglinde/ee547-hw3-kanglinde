import sys
import argparse
import json
import re
import boto3
from botocore.exceptions import ClientError
import copy

STOPWORDS = {
    'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
    'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during',
    'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
    'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might',
    'can', 'this', 'that', 'these', 'those', 'we', 'our', 'use', 'using',
    'based', 'approach', 'method', 'paper', 'propose', 'proposed', 'show'
}

def extract_keywords(abstract):
    words = re.split(r'[,;.!?\n ]+', abstract)
    words_freq = {}
    for word in words:
        word = word.lower()
        if word in STOPWORDS or not word.isalnum(): 
            continue
        if word in words_freq:
            words_freq[word] += 1
        else:
            words_freq[word] = 1
    top_num = 10
    keywords = []
    for i in range(top_num):
        if len(words_freq) == 0: break
        top_word = max(words_freq, key=lambda k: words_freq[k])
        keywords.append(top_word)
        words_freq.pop(top_word)
    return keywords

def parse_arg():
    parser = argparse.ArgumentParser()
    parser.add_argument('papers_json_path')
    parser.add_argument('table_name')
    parser.add_argument('--region', default='us-east-1')
    return parser.parse_args()

def read_data(data_file):
    try:
        print(f"Loading papers from papers.json...")
        with open(data_file, 'r') as file:
            papers = json.load(file)
    except Exception as e:
        print(str(e))
        sys.exit(1)
    return papers

def prepare_data(data):
    # add keywords, and remove some irrelevant/useless data
    print(f"Extracting keywords from abstracts...")
    for paper in data:
        paper['keywords'] = extract_keywords(paper['abstract'])
        paper.pop("abstract_stats", None)
        paper.pop("updated", None)

def delete_table(dynamodb, table_name):
    try:
        table = dynamodb.Table(table_name)
        table.delete()
        table.wait_until_not_exists()
    except ClientError as e:
        return
    except Exception as e:
        print(str(e))
        sys.exit(1)

def create_table(dynamodb, table_name):
    try:
        table = dynamodb.create_table(
            TableName = table_name,
            AttributeDefinitions = [
                {'AttributeName': 'PK', 'AttributeType': 'S'},
                {'AttributeName': 'SK', 'AttributeType': 'S'},
                {'AttributeName': 'GSI1PK', 'AttributeType': 'S'},
                {'AttributeName': 'GSI2PK', 'AttributeType': 'S'},
                {'AttributeName': 'GSI3PK', 'AttributeType': 'S'}
            ],
            KeySchema = [
                {'AttributeName': 'PK', 'KeyType': 'HASH'},
                {'AttributeName': 'SK', 'KeyType': 'RANGE'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'AuthorIndex',
                    'KeySchema': [{'AttributeName': 'GSI1PK', 'KeyType': 'HASH'}],
                    'Projection': { 'ProjectionType': 'ALL' },
                },
                {
                    'IndexName': 'PaperIdIndex',
                    'KeySchema': [{'AttributeName': 'GSI2PK', 'KeyType': 'HASH'}],
                    'Projection': { 'ProjectionType': 'ALL' },
                },
                {
                    'IndexName': 'KeywordIndex',
                    'KeySchema': [{'AttributeName': 'GSI3PK', 'KeyType': 'HASH'}],
                    'Projection': { 'ProjectionType': 'ALL' },
                }
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        print(f"Creating DynamoDB table: {table_name}")
        print(f"Creating GSIs: AuthorIndex, PaperIdIndex, KeywordIndex")
        table.wait_until_exists()
        table.load()
        print(f"Table {table_name} is {table.table_status}")
        return table
    except Exception as e:
        print(str(e))
        sys.exit(1)

def create_items(table, data):
    try:
        count = [0] * 4
        with table.batch_writer() as batch:
            for item in data:
                # Category (main table)
                for cat in item['categories']:
                    item = item | {
                        'PK': f"CATEGORY#{cat}", 
                        'SK': item['published']
                    }
                    batch.put_item(Item=item)
                    count[0] += 1
                # AuthorIndex
                for auth in item['authors']:
                    item = item | {
                        'PK': f'AUTHOR#{auth}',
                        'SK': item['published'],
                        'GSI1PK': auth
                    }
                    batch.put_item(Item=item)
                    count[1] += 1
                # PaperIdIndex
                item = item | {
                    'PK': f"PAPER#{item['arxiv_id']}",
                    'SK': item['published'],
                    'GSI2PK': item['arxiv_id'],
                }
                batch.put_item(Item=item)
                count[2] += 1
                # KeywordIndex
                for word in item['keywords']:
                    item = item | {
                        'PK': f"KEYWORD#{word}",
                        'SK': item['published'],
                        'GSI3PK': word
                    }
                    batch.put_item(Item=item)
                    count[3] += 1
        return count
    except Exception as e:
        print(str(e))
        sys.exit(1)

def report(num_item, num_data):
    print(f"Created {sum(num_item)} DynamoDB items (denormalized)")
    print(f"Denormalization factor: {(sum(num_item)/num_data):.1f}x\n")
    print(f"Storage breakdown:")
    print(f"  - Category items: {num_item[0]} ({(num_item[0]/num_data):.1f} per paper avg)")
    print(f"  - Author items: {num_item[1]} ({(num_item[1]/num_data):.1f} per paper avg)")
    print(f"  - Keyword items: {num_item[3]} ({(num_item[3]/num_data):.1f} per paper avg)")
    print(f"  - Paper ID items: {num_item[2]} ({(num_item[2]/num_data):.1f} per paper)")

def main():
    # papers_json_path, table_name, region
    args = parse_arg()

    dynamodb = boto3.resource('dynamodb', region_name=args.region)
    # delete old table
    delete_table(dynamodb, args.table_name)
    # create new table
    table = create_table(dynamodb, args.table_name)

    # read papers.json
    data = read_data(args.papers_json_path)
    prepare_data(data)
    print(f"Loaded {len(data)} papers")

    # data -> table
    count = create_items(table, data)

    # Output stats
    report(count, len(data))

if __name__ == "__main__":
    main()