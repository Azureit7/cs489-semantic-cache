"""Tiny CloudWatch Logs shipper: tails the service log and pushes new lines to
CloudWatch Logs using the instance role (no keys). Usage:
    python deploy/ship_logs.py /var/log/semcache.log /cs489/semcache
Log stream name = instance id."""
import sys, time, urllib.request, boto3

path, group = sys.argv[1], sys.argv[2]


def imds(p):
    tok = urllib.request.urlopen(urllib.request.Request(
        "http://169.254.169.254/latest/api/token", method="PUT",
        headers={"X-aws-ec2-metadata-token-ttl-seconds": "300"}), timeout=3).read().decode()
    return urllib.request.urlopen(urllib.request.Request(
        "http://169.254.169.254/latest/meta-data/" + p, headers={"X-aws-ec2-metadata-token": tok}), timeout=3).read().decode()


region = imds("placement/region")
stream = imds("instance-id")
logs = boto3.client("logs", region_name=region)
try:
    logs.create_log_stream(logGroupName=group, logStreamName=stream)
except logs.exceptions.ResourceAlreadyExistsException:
    pass
buf = []
last = time.time()
with open(path, "r", errors="replace") as f:
    f.seek(0, 2)
    while True:
        line = f.readline()
        if line:
            if line.strip():
                buf.append({"timestamp": int(time.time() * 1000), "message": line.rstrip()[:8000]})
        else:
            time.sleep(1)
        if buf and (len(buf) >= 50 or time.time() - last > 5):
            logs.put_log_events(logGroupName=group, logStreamName=stream, logEvents=buf)
            buf, last = [], time.time()
