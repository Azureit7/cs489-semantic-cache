import sys
from xml.sax.saxutils import escape
cells = []; nid = [1]
def nxt(): nid[0] += 1; return f"c{nid[0]}"
S = 10  # 1 unit = 10 px; matplotlib y is up (0-96), draw.io y is down
def X(x): return round(x * S)
def Y(y): return round((96 - y) * S)
def group(x, y, w, h, color, label, dashed=False, fill="none", fs=12, lw=2, lblcol=None, align="left"):
    st = f"rounded=0;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={color};strokeWidth={lw};fontColor={lblcol or color};fontStyle=1;fontSize={fs};verticalAlign=top;align={align};spacingLeft=8;spacingTop=2;" + ("dashed=1;dashPattern=8 4;" if dashed else "")
    cid = nxt(); cells.append(f'<mxCell id="{cid}" value="{escape(label)}" style="{st}" vertex="1" parent="1"><mxGeometry x="{X(x)}" y="{Y(y+h)}" width="{round(w*S)}" height="{round(h*S)}" as="geometry"/></mxCell>'); return cid
def icon(x, y, w, h, color, res, label, shape=None):
    st = ("sketch=0;outlineConnect=0;fontColor=#232F3E;fillColor=" + color + ";strokeColor=#ffffff;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;"
          + (f"shape=mxgraph.aws4.{shape};" if shape else f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};"))
    cid = nxt(); cells.append(f'<mxCell id="{cid}" value="{escape(label)}" style="{st}" vertex="1" parent="1"><mxGeometry x="{X(x)}" y="{Y(y+h)}" width="{round(w*S*0.7)}" height="{round(h*S*0.7*1.15)}" as="geometry"/></mxCell>'); return cid
def text(x, y, w, label, fs=11, color="#232F3E", fill="none"):
    cid = nxt(); cells.append(f'<mxCell id="{cid}" value="{escape(label)}" style="text;html=1;whiteSpace=wrap;align=center;verticalAlign=middle;fontSize={fs};fontColor={color};fillColor={fill};strokeColor=none;" vertex="1" parent="1"><mxGeometry x="{X(x)}" y="{Y(y)}" width="{round(w*S)}" height="30" as="geometry"/></mxCell>'); return cid
def edge(p, q, color="#232F3E", dashed=False, label=""):
    st = f"endArrow=block;html=1;strokeColor={color};strokeWidth=2;fontSize=10;" + ("dashed=1;" if dashed else "")
    cid = nxt(); cells.append(f'<mxCell id="{cid}" value="{escape(label)}" style="{st}" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{X(p[0])}" y="{Y(p[1])}" as="sourcePoint"/><mxPoint x="{X(q[0])}" y="{Y(q[1])}" as="targetPoint"/></mxGeometry></mxCell>'); return cid
AWS_DARK="#232F3E"; GREEN="#248814"; BLUE="#147EB8"; ORANGE="#ED7100"; RED="#D13212"; PURPLE="#8C4FFF"; PINK="#E7157B"
text(1.5, 94.5, 110, "CS489 Phase 2 - Semantic cache for LLM applications on AWS (as deployed, eu-north-1)", 16)
group(1, 3, 158, 88, AWS_DARK, "AWS Cloud", fs=14)
group(3, 5, 154, 82, BLUE, "Region: eu-north-1 (Stockholm)", dashed=True, fs=13)
group(134, 8, 22, 76, "#7D8998", "Regional services (outside the VPC)", dashed=True, fs=11, lw=1)
icon(139, 70, 11, 8, "#3F8624", "s3", "Amazon S3 (versioning, BPA on)\ncs489-semcache-247963")
icon(139, 55, 11, 8, "#01A88D", "bedrock", "Amazon Bedrock\nNova Micro (EU profile)")
icon(139, 40, 11, 8, ORANGE, "lambda", "Lambda cs489-results-summary\n(S3 event, own role + logs)")
icon(139, 26, 11, 8, PINK, "cloudwatch_2", "CloudWatch dashboard,\nalarms, Logs /cs489/semcache")
icon(139, 12.5, 11, 8, RED, "identity_and_access_management", "IAM roles (no access keys)")
group(6, 9, 74, 74, BLUE, "Availability Zone A (eu-north-1a)", dashed=True, fs=12, lw=1)
group(82, 9, 50, 74, BLUE, "Availability Zone B (eu-north-1b)", dashed=True, fs=12, lw=1)
group(8, 11, 122, 56, GREEN, "VPC cs489-vpc  10.0.0.0/16", fs=12)
group(10, 41, 40, 21, GREEN, "Public subnet 1: 10.0.0.0/24", fill="#E9F3E6", fs=11, lw=1)
group(88, 41, 40, 21, GREEN, "Public subnet 2: 10.0.2.0/24", fill="#E9F3E6", fs=11, lw=1)
group(10, 13, 50, 25, BLUE, "Private subnet 1: 10.0.1.0/24", fill="#E6F2F8", fs=11, lw=1)
group(78, 13, 50, 25, BLUE, "Private subnet 2: 10.0.3.0/24", fill="#E6F2F8", fs=11, lw=1)
group(53, 43, 32, 17, RED, "Security group: HTTP 80 from internet", fs=10, lw=1)
alb = icon(63, 46.5, 12, 7, PURPLE, "elastic_load_balancing", "Application Load Balancer")
nat = icon(15, 44.5, 9, 6.5, PURPLE, None, "NAT gateway", shape="nat_gateway")
group(12, 14.5, 114, 18.5, ORANGE, "Auto Scaling group cs489-semcache-asg (min 2, max 4, CPU target 40%) - launch template, AMI from pipeline run", dashed=True, fs=10)
group(14, 15.3, 44, 13.2, RED, "SG: port 8000 from ALB SG only", fs=9, lw=1)
group(80, 15.3, 44, 13.2, RED, "SG: port 8000 from ALB SG only", fs=9, lw=1)
e1 = icon(30, 18.6, 11, 6, ORANGE, "ec2", "Web instance m7i-flex.large")
e2 = icon(96, 18.6, 11, 6, ORANGE, "ec2", "Web instance m7i-flex.large")
igw = icon(63, 73, 12, 6, PURPLE, None, "Internet gateway", shape="internet_gateway")
icon(36, 73.5, 6, 6, AWS_DARK, "users", "Users / demo clients", shape=None)
group(8.5, 69, 24, 10.2, "#7D8998", "Default VPC 172.31.0.0/16", dashed=True, fs=9, lw=1)
icon(10.5, 70.2, 6.5, 5, ORANGE, "ec2", "Pipeline EC2")
text(18, 76.8, 14, "SSH 22 only from team IP; stopped when idle", 8, "#232F3E", "#FFFFFF")
text(107, 74.5, 30, "Provisioned with CloudFormation: cs489-semcache + cs489-lambda stacks", 9, "#545B64", "#F2F3F3")
edge((41.5, 76), (62.6, 76), label="1 HTTP")
edge((69, 72.6), (69, 54.2), label="2 to ALB")
edge((64, 46.3), (38, 25.2)); edge((74, 46.3), (101, 25.2)); text(60, 38, 20, "3 forward :8000 (health check /stats)", 9, "#232F3E", "#FFFFFF")
edge((33, 21.6), (21, 44.2), "#545B64", True, "4 egress")
edge((24.2, 49), (62.6, 74.6), "#545B64", True, "NAT -> IGW")
edge((107, 22), (139, 72), "#3F8624", label="S3 via free gateway endpoint")
edge((107, 23.5), (139, 57), "#01A88D", label="5 miss -> LLM")
edge((107, 26), (139, 30), PINK, True, "6 logs + metrics")
text(25, 5.6, 110, "Flow: user -> IGW -> ALB (public subnets, 2 AZs) -> web instances (private subnets). Cache hit: answered locally. Miss: Bedrock via NAT. Results and logs: S3 and CloudWatch. Deployed from deploy/cloudformation/stack.yaml.", 10, "#232F3E", "#FFFFFF")
xml = ('<mxfile host="app.diagrams.net"><diagram name="CS489 AWS architecture" id="cs489"><mxGraphModel dx="1600" dy="960" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1700" pageHeight="1000" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
       + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
open(sys.argv[1], "w", encoding="utf-8").write(xml); print("saved", len(cells), "cells")
