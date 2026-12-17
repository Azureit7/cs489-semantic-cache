#!/bin/bash
exec > /var/log/cs489-userdata.log 2>&1
set -x
apt-get update -y
apt-get install -y unzip python3-boto3
cat > /home/ubuntu/bootstrap.sh <<'EOS'
#!/bin/bash
cd ~
python3 -c "import boto3; boto3.client('s3',region_name='eu-north-1').download_file('cs489-semcache-247963','semcache.zip','semcache.zip')"
unzip -o semcache.zip
cd semcache
bash deploy/setup_ec2.sh && bash deploy/run_all.sh
echo "EXIT=$?"
EOS
chown ubuntu:ubuntu /home/ubuntu/bootstrap.sh
sudo -u ubuntu -H bash -c 'nohup bash /home/ubuntu/bootstrap.sh > /home/ubuntu/bootstrap.log 2>&1 &'