Schema Design Decisions:
Why did you choose your partition key structure?
How many GSIs did you create and why?
What denormalization trade-offs did you make?

Denormalization Analysis:
Average number of DynamoDB items per paper
Storage multiplication factor
Which access patterns caused the most duplication?

Query Limitations:
What queries are NOT efficiently supported by your schema?
Examples: “Count total papers by author”, “Most cited papers globally”
Why are these difficult in DynamoDB?

When to Use DynamoDB:
Based on this exercise, when would you choose DynamoDB over PostgreSQL?
What are the key trade-offs?

EC2 Deployment:
Your EC2 instance public IP
IAM role ARN used
Any challenges encountered during deployment
