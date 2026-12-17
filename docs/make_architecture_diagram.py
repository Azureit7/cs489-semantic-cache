import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch

OUT = sys.argv[1]
fig, ax = plt.subplots(figsize=(16, 9.6), dpi=130); ax.set_xlim(0, 160); ax.set_ylim(0, 96); ax.axis("off")
AWS_DARK = "#232F3E"; GREEN = "#248814"; BLUE = "#147EB8"; ORANGE = "#ED7100"; RED = "#D13212"; PURPLE = "#8C4FFF"; PINK = "#E7157B"

def box(x, y, w, h, ec, fc="none", ls="-", lw=1.6, label=None, lc=None, fs=10, lx=None, ly=None, bold=True):
    ax.add_patch(Rectangle((x, y), w, h, fill=fc != "none", fc=fc, ec=ec, lw=lw, ls=ls, zorder=1))
    if label:
        ax.text(lx if lx is not None else x + 1.2, ly if ly is not None else y + h - 1.4, label, color=lc or ec, fontsize=fs, va="top", ha="left", weight="bold" if bold else "normal", zorder=5)

def icon(x, y, color, text, label, w=11, h=8, fs=7.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1", fc=color, ec="none", zorder=4))
    ax.text(x + w / 2, y + h / 2, text, color="white", ha="center", va="center", fontsize=fs + 1.5, weight="bold", zorder=5)
    ax.text(x + w / 2, y - 0.8, label, color="#16191F", ha="center", va="top", fontsize=fs, zorder=5)

def arrow(p, q, color="#16191F", ls="-", style="-|>", rad=0.0, lw=1.4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, color=color, lw=lw, ls=ls, connectionstyle=f"arc3,rad={rad}", zorder=6))

def note(x, y, t, color="#16191F", fs=7.6, ha="center"):
    ax.text(x, y, t, color=color, fontsize=fs, ha=ha, va="center", zorder=7,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C8CED8", lw=0.6))

ax.text(1.5, 94.5, "CS489 Phase 2 - Semantic cache for LLM applications on AWS (as deployed, eu-north-1)", fontsize=13, weight="bold", color=AWS_DARK, va="top")
# cloud + region
box(1, 3, 158, 88, AWS_DARK, label="AWS Cloud (account 110936969125)", fs=10.5)
box(3, 5, 154, 82, BLUE, ls=(0, (6, 3)), label="Region: eu-north-1 (Stockholm)", fs=10)
# outside-VPC regional services (right column)
box(134, 8, 22, 76, "#7D8998", ls=(0, (2, 2)), lw=1, label="Regional services\n(outside the VPC)", fs=8.5, lc="#545B64")
icon(139, 70, "#3F8624", "S3", "Amazon S3 (versioning, BPA on)\ncs489-semcache-247963", fs=6.4)
icon(139, 55, "#01A88D", "BR", "Amazon Bedrock\nNova Micro (EU profile)", fs=6.8)
icon(139, 40, "#ED7100", "λ", "Lambda cs489-results-summary\n(S3 event, own role + logs)", fs=6.8)
icon(139, 26, PINK, "CW", "CloudWatch\ndashboard + alarms\n+ Logs /cs489/semcache", fs=6.8)
icon(139, 12.5, RED, "IAM", "IAM roles (no access keys)", fs=6.4)

# AZ and VPC
box(6, 9, 74, 74, BLUE, ls=(0, (4, 3)), lw=1.3, label="Availability Zone A (eu-north-1a)", fs=9)
box(82, 9, 50, 74, BLUE, ls=(0, (4, 3)), lw=1.3, label="Availability Zone B (eu-north-1b)", fs=9)
box(8, 11, 122, 56, GREEN, lw=1.8, label="VPC cs489-vpc  10.0.0.0/16", fs=9.5, ly=66.4)
box(10, 41, 40, 21, GREEN, fc="#E9F3E6", lw=1.2, label="Public subnet 1: 10.0.0.0/24", fs=8.5, ly=61.4)
box(88, 41, 40, 21, GREEN, fc="#E9F3E6", lw=1.2, label="Public subnet 2: 10.0.2.0/24", fs=8.5, ly=61.4)
box(10, 13, 50, 25, BLUE, fc="#E6F2F8", lw=1.2, label="Private subnet 1: 10.0.1.0/24", fs=8.5, ly=37.4)
box(78, 13, 50, 25, BLUE, fc="#E6F2F8", lw=1.2, label="Private subnet 2: 10.0.3.0/24", fs=8.5, ly=37.4)
# ALB spans both public subnets
box(53, 43, 32, 17, RED, lw=1.3, label="SG: HTTP 80 from internet", fs=7, ly=59.4)
icon(63, 46.5, PURPLE, "ALB", "Application Load Balancer", w=12, h=7, fs=7)
icon(15, 44.5, PURPLE, "NAT", "NAT gateway", w=9, h=6.5, fs=7)
# ASG
box(12, 14.5, 114, 18.5, ORANGE, ls=(0, (5, 3)), lw=1.6, label="Auto Scaling group cs489-semcache-asg (min 2, max 4, CPU target 40%) - launch template, AMI from pipeline run", fs=7.6, ly=32.6)
box(14, 15.3, 44, 13.2, RED, lw=1.1, label="SG: port 8000 from ALB SG only", fs=6.6, ly=28.2)
box(80, 15.3, 44, 13.2, RED, lw=1.1, label="SG: port 8000 from ALB SG only", fs=6.6, ly=28.2)
icon(30, 18.6, "#ED7100", "EC2", "Web instance m7i-flex.large", w=11, h=6, fs=6.6)
icon(96, 18.6, "#ED7100", "EC2", "Web instance m7i-flex.large", w=11, h=6, fs=6.6)
# top band
icon(63, 73, PURPLE, "IGW", "Internet gateway", w=12, h=6)
ax.add_patch(plt.Circle((38, 77.8), 1.7, fc=AWS_DARK, ec="none", zorder=4)); ax.add_patch(Rectangle((35.6, 73.4), 4.8, 2.7, fc=AWS_DARK, ec="none", zorder=4))
ax.text(38, 72.2, "Users / demo clients", fontsize=7.5, ha="center", va="top", color="#16191F")
box(8.5, 69, 24, 10.2, "#7D8998", ls=(0, (2, 2)), lw=1, label="Default VPC 172.31.0.0/16", fs=6.4, lc="#545B64", ly=78.9)
icon(10.5, 70.2, "#ED7100", "EC2", "Pipeline EC2", w=6.5, h=5, fs=5.6)
note(24.5, 72.6, "SSH 22 only\nfrom team IP;\nstopped when idle", fs=5.2)
# flows
arrow((41.5, 76), (62.6, 76)); note(51, 78.3, "1 HTTP", fs=7)
arrow((69, 72.6), (69, 54.2)); note(77, 64.5, "2 to ALB", fs=7)
arrow((64, 46.3), (38, 25.2)); arrow((74, 46.3), (101, 25.2)); note(70, 36.5, "3 forward :8000\n(health check /stats)", fs=6.8)
arrow((33, 21.6), (21, 44.2), color="#545B64", ls="--", rad=0.15); note(13.5, 33.6, "4 egress", fs=6.4)
arrow((24.2, 49), (62.6, 74.6), color="#545B64", ls="--", rad=-0.2); note(40, 62.3, "NAT -> IGW", fs=6.2)
arrow((107, 22), (139.0, 72), color="#3F8624", rad=0.0); note(124, 64, "S3 via free\ngateway endpoint", fs=6.4, color="#3F8624")
arrow((107, 23.5), (139.0, 57), color="#01A88D"); note(123, 48, "5 miss -> LLM", fs=6.8, color="#01A88D")
arrow((107, 26), (139.0, 30), color=PINK, ls="--"); note(123, 29.2, "6 logs + metrics", fs=6.6, color=PINK)
ax.text(107, 73.5, "Provisioned with CloudFormation:\ncs489-semcache + cs489-lambda stacks", fontsize=7, color="#545B64", ha="center", va="center", zorder=7, bbox=dict(boxstyle="round,pad=0.3", fc="#F2F3F3", ec="#C8CED8"))
note(80, 5.0, "Flow: user -> IGW -> ALB (public subnets, 2 AZs) -> web instances (private subnets). Cache hit: answered locally. Miss: Bedrock via NAT. Results and logs: S3 and CloudWatch. Deployed from deploy/cloudformation/stack.yaml.", fs=7)
fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print("saved", OUT)
