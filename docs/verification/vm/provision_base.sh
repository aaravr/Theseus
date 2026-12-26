#!/bin/sh
# Provision the base image (vm-procedure.md section 4.3). Run by Z0 as root on the VM console, network attached:
# the only time the VM has a network. Argument: the verified installer ISO's SHA-256 (section 2), typed by Z0.
# Every command must succeed. Any failure stops here; Z0 then rebuilds from section 4.1.
set -eu
[ "$(id -u)" -eq 0 ] || { echo "STOP: run as root"; exit 1; }
[ $# -eq 1 ] || { echo "STOP: usage: provision_base.sh <installer-sha256>"; exit 1; }
case "$1" in *[!0-9a-f]*) echo "STOP: installer hash must be lowercase hex"; exit 1 ;; esac
[ "${#1}" -eq 64 ] || { echo "STOP: installer hash must be 64 characters"; exit 1; }
HERE=$(dirname "$0")
export DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8

apt-get update
apt-get install -y --no-install-recommends git podman python3 python3-pytest uidmap slirp4netns crun
# Remove what the installer may have added; only installed matches are purged.
remove=$(dpkg-query -W -f='${Package} ${db:Status-Abbrev}\n' | awk '$2 ~ /^i/ {print $1}' |
         grep -E '^(openssh-server|linux-cloud-tools.*|hyperv-daemons|unattended-upgrades|snapd|cloud-init)$' || true)
[ -z "$remove" ] || apt-get purge -y $remove
apt-get autoremove --purge -y
apt-mark hold git podman python3 python3-pytest uidmap slirp4netns crun
systemctl mask systemd-resolved.service systemd-timesyncd.service systemd-networkd.service \
               systemd-networkd-wait-online.service apt-daily.timer apt-daily-upgrade.timer motd-news.timer

cat > /etc/modprobe.d/theseus-seal.conf <<'EOF'
install hv_sock /bin/false
install hv_utils /bin/false
install hv_balloon /bin/false
install vsock /bin/false
install vsock_loopback /bin/false
install vmw_vsock_virtio_transport /bin/false
install vmw_vsock_virtio_transport_common /bin/false
install vmw_vsock_vmci_transport /bin/false
install 9p /bin/false
install 9pnet /bin/false
install 9pnet_virtio /bin/false
install virtiofs /bin/false
install cifs /bin/false
install smbfs_common /bin/false
install ksmbd /bin/false
install nfs /bin/false
install nfsv3 /bin/false
install nfsv4 /bin/false
install nfsd /bin/false
install fscache /bin/false
EOF
update-initramfs -u

# Subject users: locked, no sudo, no keys. Non-overlapping subordinate ID ranges for rootless Podman.
useradd -m -s /bin/bash tester
useradd -m -d /home/theseus-launcher -s /usr/sbin/nologin theseus-launcher
passwd -l tester
passwd -l theseus-launcher
for u in tester theseus-launcher; do
  sed -i "/^$u:/d" /etc/subuid /etc/subgid
done
usermod --add-subuids 200000-265535 --add-subgids 200000-265535 tester
usermod --add-subuids 300000-365535 --add-subgids 300000-365535 theseus-launcher
[ "$(grep -c '' /etc/subuid)" -eq "$(grep -c '' /etc/subgid)" ] || { echo "STOP: subuid/subgid entry counts differ"; exit 1; }
grep -qx 'tester:200000:65536' /etc/subuid && grep -qx 'tester:200000:65536' /etc/subgid
grep -qx 'theseus-launcher:300000:65536' /etc/subuid && grep -qx 'theseus-launcher:300000:65536' /etc/subgid
loginctl enable-linger tester theseus-launcher

# Procedure configuration and the sealed procedure scripts.
install -d -m 0755 /etc/theseus-vm
printf 'base\n' > /etc/theseus-vm/environment
printf '%s\n' "$1" > /etc/theseus-vm/installer.sha256
install -d -m 0500 /opt/theseus-vm
install -m 0500 "$HERE/seal_check.py" "$HERE/guest_run.py" /opt/theseus-vm/

# No credentials or keys anywhere, including installer-created ones.
for h in /root /home/*; do
  rm -rf "$h/.ssh"
done
rm -f /root/.bash_history /home/*/.bash_history

# Initialise each subject's rootless Podman storage once, so later inspection finds a settled store.
for u in tester theseus-launcher; do
  uid=$(id -u "$u")
  for i in 1 2 3 4 5 6 7 8 9 10; do [ -d "/run/user/$uid" ] && break; sleep 1; done
  [ -d "/run/user/$uid" ] || { echo "STOP: /run/user/$uid missing for $u"; exit 1; }
  setpriv --reuid="$uid" --regid="$(id -g "$u")" --init-groups -- \
    env -i HOME="$(getent passwd "$u" | cut -d: -f6)" PATH=/usr/bin:/bin XDG_RUNTIME_DIR="/run/user/$uid" podman images >/dev/null
done
echo PROVISIONED
