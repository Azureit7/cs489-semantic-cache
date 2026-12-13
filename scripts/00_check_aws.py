"""Pre-flight check: identity, S3 bucket, Bedrock model access. Makes ONE tiny
LLM call (well under $0.001)."""
import boto3

from _common import setup
from semcache import storage

cfg, _ = setup()
print("Region:", cfg["aws_region"])
ident = boto3.client("sts", region_name=cfg["aws_region"]).get_caller_identity()
print("Caller ARN:", ident["Arn"])

if storage.enabled(cfg):
    s3 = storage.client(cfg)
    s3.head_bucket(Bucket=cfg["s3_bucket"])
    print("S3 bucket OK:", cfg["s3_bucket"])
else:
    print("!! S3 bucket not configured: set s3_bucket in config.yaml or S3_BUCKET env var")

if cfg["llm_backend"] == "bedrock":
    from semcache.llm import BedrockLLM
    llm = BedrockLLM(cfg)
    ans, tin, tout, ms = llm.generate("In one sentence, what is cloud computing?")
    print(f"Bedrock OK ({llm.model_id}): {tin} in / {tout} out tokens, {ms:.0f} ms")
    print("Answer:", ans[:200])

if cfg["ec2_price_per_hour"] <= 0:
    print("!! ec2_price_per_hour is 0: put the on-demand price of", cfg["ec2_instance_type"], "in config.yaml")
