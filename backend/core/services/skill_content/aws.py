"""AWS: the core services, IAM, S3, EC2 and VPC, then a highly available design for interviews."""
from textwrap import dedent


def _code(text):
    return dedent(text).strip('\n')


TRACK = {
    'key': 'aws',
    'name': 'AWS',
    'blurb': 'You have used AWS for backups, and many remote jobs run on it, so you must name the core services and explain a simple, safe setup.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'Core AWS services, regions and zones',
            'goal': 'Say what each core service is for and how regions and availability zones keep apps running.',
            'points': [
                'EC2 gives you virtual servers (instances). S3 stores files as objects in buckets. RDS runs '
                'managed databases like PostgreSQL. Lambda runs your code on events, with no server to manage.',
                'IAM controls who can do what. A VPC is your private network in AWS. CloudWatch collects '
                'metrics and logs and raises alarms.',
                'A region is a separate area of the world, like eu-west-1 (Ireland) or af-south-1 (Cape Town). '
                'Your data stays in the region you choose. Prices and services differ a little by region.',
                'Each region has several availability zones (AZs): separate data centres with their own power '
                'and network, linked by fast connections. Spread servers over two or more AZs to survive one failing.',
                'Most services work per region. IAM is global. S3 bucket names must be unique across all '
                'AWS accounts.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    aws configure                     # access key, secret, default region, output
                    aws sts get-caller-identity       # who am I signed in as?
                    aws ec2 describe-regions --query "Regions[].RegionName" --output text
                    aws ec2 describe-availability-zones --region eu-west-1 \\
                        --query "AvailabilityZones[].ZoneName"
                    aws s3 ls                         # my buckets
                '''),
                'note': 'First checks with the AWS CLI: who you are, which regions and zones exist, and your buckets.',
            },
            'quiz': [
                {'q': ('You want code to run each time a file lands in S3, with no server to look after. '
                       'Which service?'),
                 'options': ['EC2', 'Lambda', 'RDS', 'CloudWatch'],
                 'answer': 1,
                 'why': ('Lambda runs a function when an event happens, like a new S3 object. '
                         'You pay only while it runs.')},
                {'q': 'Why put two web servers in different availability zones?',
                 'options': ['It costs less than one zone',
                             'One zone allows only one server',
                             'The app keeps running if one data centre fails'],
                 'answer': 2,
                 'why': ('AZs have separate power and network. '
                         'A fire or power cut in one does not take down the other.')},
                {'q': 'Which service gives you PostgreSQL with automatic backups and patching?',
                 'options': ['RDS', 'S3', 'EC2 with Docker', 'Lambda'],
                 'answer': 0,
                 'why': ('RDS is managed: AWS runs backups and updates. '
                         'On EC2 with Docker you would do all of that yourself.')},
            ],
        },
        {
            'level': 'Basics',
            'title': 'IAM: users, roles, policies, least privilege',
            'goal': 'Give people and programs only the access they need, and explain users, roles and policies.',
            'points': [
                'The root user is the email that opened the account. It can do everything, even close the '
                'account. Turn on MFA for it, make no access keys for it, and do not use it day to day.',
                'An IAM user is a long term identity for a person or a program, with a password or access keys. '
                'Many teams now give people access through IAM Identity Center instead.',
                'A role has no long term password or keys. Something assumes it and gets short lived keys: '
                'an EC2 instance, a Lambda function, or a person from another account.',
                'A policy is a JSON document that allows or denies actions on resources. You attach it to a '
                'user, group or role. Everything starts denied, and an explicit Deny always wins.',
                'Least privilege: start with nothing and add only the actions and resources the job needs. '
                'Turn on MFA for every person.',
            ],
            'example': {
                'lang': 'json',
                'code': _code('''
                    {
                      "Version": "2012-10-17",
                      "Statement": [
                        {
                          "Effect": "Allow",
                          "Action": ["s3:PutObject", "s3:GetObject"],
                          "Resource": "arn:aws:s3:::school-db-backups/*"
                        },
                        {
                          "Effect": "Allow",
                          "Action": "s3:ListBucket",
                          "Resource": "arn:aws:s3:::school-db-backups"
                        }
                      ]
                    }
                '''),
                'note': ('A backup script can list one bucket and read and write its files, nothing else; '
                         'ListBucket is on the bucket, the object actions are on bucket/*.'),
            },
            'quiz': [
                {'q': 'A Django app on EC2 must upload files to S3. What is the safest way to give it access?',
                 'options': ['Put an IAM user\'s access keys in the .env file',
                             'Attach an IAM role to the instance',
                             'Use the root user\'s keys',
                             'Make the bucket public'],
                 'answer': 1,
                 'why': ('The instance gets short lived keys from the role, and they rotate by themselves. '
                         'No keys sit in files.')},
                {'q': ('One policy allows s3:* on a bucket. Another policy on the same user denies '
                       's3:DeleteObject. Can the user delete objects?'),
                 'options': ['No, an explicit Deny always wins',
                             'Yes, the wider Allow wins',
                             'Yes, the newest policy wins'],
                 'answer': 0,
                 'why': ('AWS checks every policy that applies. '
                         'One explicit Deny beats any number of Allows.')},
                {'q': 'What should you do with the root user after you open an account?',
                 'options': ['Use it for daily work, since it never hits a permission error',
                             'Share it with the team',
                             'Turn on MFA, keep it locked away, and use other identities every day'],
                 'answer': 2,
                 'why': ('Root cannot be limited by policies. '
                         'If it leaks, the whole account is lost.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'S3: buckets, storage classes and backups',
            'goal': 'Keep backups in S3 the right way: versioned, cheaper as they age, and easy to restore.',
            'points': [
                'A bucket holds objects. An object is a file plus metadata, found by its key, like '
                'db/2026-12-09.dump. Folders are only key prefixes.',
                'Storage classes trade price for access: Standard for files you read often, Standard-IA '
                'for rare reads, the Glacier classes for archives, Intelligent-Tiering when you cannot guess.',
                'Versioning keeps every old version when a file is overwritten or deleted. A delete only adds '
                'a delete marker, so you can still get the file back.',
                'Lifecycle rules act on age: move backups to Glacier after 30 days, delete them after a year, '
                'clean up old versions. You set them once per bucket.',
                'New buckets block public access and encrypt objects by default. Keep it that way for backups.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # make a bucket and turn on versioning
                    aws s3 mb s3://school-db-backups --region eu-west-1
                    aws s3api put-bucket-versioning --bucket school-db-backups \\
                        --versioning-configuration Status=Enabled

                    # nightly: dump PostgreSQL and upload it to a cheaper class
                    pg_dump -Fc -U postgres school > /tmp/school.dump
                    aws s3 cp /tmp/school.dump s3://school-db-backups/db/$(date +%F).dump \\
                        --storage-class STANDARD_IA

                    # list, then download one to restore
                    aws s3 ls s3://school-db-backups/db/
                    aws s3 cp s3://school-db-backups/db/2026-12-09.dump /tmp/restore.dump
                '''),
                'note': 'A versioned bucket, a nightly database dump sent to Standard-IA, and the two commands you need to restore.',
            },
            'quiz': [
                {'q': 'Someone deletes a backup file in a bucket with versioning on. What happens?',
                 'options': ['S3 adds a delete marker, and the old version can be restored',
                             'The file is gone for good',
                             'S3 refuses the delete'],
                 'answer': 0,
                 'why': ('With versioning, a plain delete hides the file behind a marker. '
                         'Remove the marker or copy the old version back.')},
                {'q': 'You keep daily database dumps, read them only to restore, and keep them a year. What fits best?',
                 'options': ['S3 Standard forever',
                             'A lifecycle rule: move to Glacier after 30 days, delete after 365',
                             'A public bucket so restores are fast'],
                 'answer': 1,
                 'why': ('Old dumps are rarely read, so a cheaper class fits. '
                         'The rule moves and deletes them without you.')},
                {'q': 'What is a "folder" in S3?',
                 'options': ['A separate bucket',
                             'A real directory on a disk',
                             'A prefix at the start of the object key'],
                 'answer': 2,
                 'why': ('S3 is flat: every object has one key. '
                         'The console shows the part before a slash as a folder.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'EC2, VPC and security groups',
            'goal': 'Launch a server in a VPC and control its traffic with security groups and network ACLs.',
            'points': [
                'An EC2 instance has a type (like t3.small: CPU and memory), an AMI (the disk image, like '
                'Ubuntu), an EBS disk, a key pair for SSH, and runs in one subnet in one AZ.',
                'A VPC is your private network with an address range like 10.0.0.0/16. Subnets split it, one '
                'AZ each. A public subnet has a route to an internet gateway; a private subnet does not.',
                'Put load balancers in public subnets, and app servers and databases in private ones. Private '
                'servers reach the internet for updates through a NAT gateway.',
                'A security group is a firewall around each instance. It is stateful: if a request is allowed '
                'in, the reply goes out by itself. It has only Allow rules.',
                'A network ACL guards a whole subnet. It is stateless, so you allow both directions, and it has '
                'Allow and Deny rules checked in number order. Most setups rely on security groups.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # a security group: HTTPS from anyone, SSH only from my address
                    aws ec2 create-security-group --group-name web-sg \\
                        --description "Web server" --vpc-id vpc-0abc1234
                    aws ec2 authorize-security-group-ingress --group-id sg-0123abcd \\
                        --protocol tcp --port 443 --cidr 0.0.0.0/0
                    aws ec2 authorize-security-group-ingress --group-id sg-0123abcd \\
                        --protocol tcp --port 22 --cidr 203.0.113.25/32

                    # launch Ubuntu into a public subnet with that group
                    aws ec2 run-instances --image-id ami-0abcd1234 --instance-type t3.small \\
                        --key-name my-laptop --subnet-id subnet-0abc1234 \\
                        --security-group-ids sg-0123abcd --count 1
                '''),
                'note': 'A security group that lets HTTPS in from anywhere and SSH from one address, then a server launched with it.',
            },
            'quiz': [
                {'q': 'Your security group allows port 443 in. Do you need an outbound rule for the replies?',
                 'options': ['Yes, one rule for each reply port',
                             'No, security groups are stateful, so replies go out by themselves',
                             'Only for IPv6 traffic'],
                 'answer': 1,
                 'why': ('A security group remembers the connection. '
                         'Replies to allowed requests pass without a rule.')},
                {'q': 'You must block one bad address range for a whole subnet. What can do it?',
                 'options': ['A network ACL Deny rule',
                             'A security group Deny rule',
                             'An IAM policy',
                             'A route table'],
                 'answer': 0,
                 'why': ('Security groups have only Allow rules. '
                         'A network ACL can Deny, and it covers the whole subnet.')},
                {'q': 'Where should the RDS database for your web app live?',
                 'options': ['In a public subnet with a public IP',
                             'In any subnet, it does not matter',
                             'In a private subnet, open only to the app servers\' security group'],
                 'answer': 2,
                 'why': ('Nobody on the internet needs to reach the database. '
                         'Only the app servers talk to it.')},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Interview: a simple highly available web app',
            'goal': 'Explain a highly available web app on AWS, with backups, shared responsibility and cost care.',
            'points': [
                'Traffic comes to an Application Load Balancer that spans two or more AZs. It sends requests '
                'only to healthy servers and ends HTTPS with a free certificate from ACM.',
                'App servers run in an Auto Scaling group across those AZs. It replaces failed servers and '
                'adds or removes them with the load. Keep servers stateless: uploads go to S3.',
                'The database is RDS Multi-AZ: a standby copy in another AZ takes over by itself if the main '
                'one fails. Automated backups give point in time restore. Test a restore.',
                'Shared responsibility: AWS secures the cloud itself (buildings, hardware, the hypervisor). '
                'You secure what you put in it: IAM, security groups, OS updates on EC2, your data.',
                'Cost care: set an alert in AWS Budgets, right size instances, stop what you do not use, '
                'watch NAT gateway and data transfer costs, and use Savings Plans for steady load.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # PostgreSQL with a standby in another AZ and 7 days of backups
                    aws rds create-db-instance --db-instance-identifier school-db \\
                        --engine postgres --db-instance-class db.t4g.medium \\
                        --allocated-storage 50 --multi-az --backup-retention-period 7 \\
                        --master-username schooladmin --manage-master-user-password \\
                        --no-publicly-accessible --storage-encrypted

                    # the Auto Scaling group keeps average CPU near 60 percent
                    aws autoscaling put-scaling-policy --auto-scaling-group-name web-asg \\
                        --policy-name cpu-60 --policy-type TargetTrackingScaling \\
                        --target-tracking-configuration file://cpu-60.json

                    # a monthly budget that emails you before the bill grows
                    aws budgets create-budget --account-id 123456789012 \\
                        --budget file://budget.json \\
                        --notifications-with-subscribers file://alerts.json
                '''),
                'note': ('Three parts of the design from the CLI: a Multi-AZ encrypted database with backups, '
                         'CPU based scaling, and a budget alert.'),
            },
            'quiz': [
                {'q': ('One EC2 server holds both the app and its database, and it goes down at night. '
                       'Which change removes that single point of failure?'),
                 'options': ['A bigger instance type with more memory and CPU',
                             'A load balancer and an Auto Scaling group over two AZs, with RDS Multi-AZ',
                             'A daily snapshot of the server, kept for a week',
                             'Moving the same server to another region'],
                 'answer': 1,
                 'why': ('A snapshot helps you recover, but the app is down until you restore. '
                         'Spare servers and a standby database keep it up.')},
                {'q': 'In the shared responsibility model, who updates the operating system on your EC2 instances?',
                 'options': ['AWS',
                             'Nobody, EC2 updates itself',
                             'You, the customer'],
                 'answer': 2,
                 'why': ('AWS secures the hardware and the hypervisor. '
                         'The operating system inside EC2 is yours to keep updated.')},
                {'q': 'Why keep web servers stateless, with uploads in S3?',
                 'options': ['So servers can be added or replaced without losing files',
                             'Because EC2 disks cannot hold files',
                             'To make the database queries faster'],
                 'answer': 0,
                 'why': ('If a file lives on one server, it is lost when that server is replaced. '
                         'In S3 every server sees the same files.')},
            ],
        },
    ],
}
