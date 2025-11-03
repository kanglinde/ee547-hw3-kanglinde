Schema Design Decisions:

-   Using 'keys" used for searching/querying as the PK in GSIs and main table makes the database much more easier to be queried and efficient when filtering data.
-   I created three GSIs in total, respectively for 'author', 'paper_id', and 'keyword', because directly query through these GSIs is much more efficient than gathering all related data and then filter out those I don't need.
-   In order to query more efficiently, I made three GSIs which as a side effect add more data to the table with duplicate values. I believe this is a trade-off between access time and storage usage.

Denormalization Analysis:

-   Average number of DynamoDB items per paper is around 14.
-   Storage multiplication factor is around 8.
-   'keyword' access caused the most duplication.

Which access patterns caused the most duplication?

Query Limitations:

-   I believe 'keyword' related querying could be improved upon my current implementation.
-   This could be difficult because DynamoDB uses NoSQL structure, so it could be less efficient or use more storage then SQL in cases that need to deal with relationships between data. The most obvious downside is the additional storage used to store duplicate data.

When to Use DynamoDB:

-   I would choose DynamoDB for large scale but simple stuctured data (e.g. simple key-value pairs). For data require handling complex relationship I would choose PostgreSQL.
-   The most obvious trade-off to me is the storage vs. access time.

EC2 Deployment:

-   My EC2 instance public IP: 174.129.66.162 (this could change after actions like 'stop'/'start')
-   IAM ARN: arn:aws:iam::929837999455:user/ee547
-   Challenges encontered: at first, when I was trying to run and interact with the api_server.py on EC2 instance, I was only able to connect to the server from within the EC2 system (through termianl ssh), but later I realized the port I actually needed to be able to connect to the server on EC2 is 'TCP 8080' instead of the 'HTTP 80'. This misunderstanding/bug took me a long time to debug.
