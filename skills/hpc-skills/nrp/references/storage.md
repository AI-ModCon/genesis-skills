# Storage on NRP

Sources: https://nrp.ai/documentation/userdocs/storage/intro/ ·
https://nrp.ai/documentation/userdocs/storage/ceph/ ·
https://nrp.ai/documentation/userdocs/storage/ceph-s3/

NRP storage is **not archival**: a volume not accessed for 6 months can be
purged without notice. Keep the only copy of important results elsewhere.

---

## Which Filesystem

| Filesystem | Good for | Avoid for |
|---|---|---|
| Ceph block (RBD), `ReadWriteOnce` | conda/pip environments, compiling, databases, many small files | Sharing between pods |
| CephFS, `ReadWriteMany` | Large files, checkpoints, datasets read by many pods in parallel | conda/pip installs, many small files |
| Ceph S3 | Moving data to and from your machine; very large datasets; per-file limit 5 TiB | Tools that need a POSIX filesystem |
| Linstor (block) | Lowest latency, HA databases; < 10 TB | Large volumes |
| CVMFS | Read-only software and datasets from OSDF origins | Writing |

CephFS has a 16 TB per-file limit and performs best with parallel streams and
aggregated (not tiny) files.

## Storage Classes by Region

| Region | Block (`ReadWriteOnce`) | CephFS (`ReadWriteMany`) |
|---|---|---|
| US West | `rook-ceph-block` (cluster default) | `rook-cephfs` |
| US Central | `rook-ceph-block-central` | `rook-cephfs-central` |
| US East | `rook-ceph-block-east` | `rook-cephfs-east` |
| US South East | `rook-ceph-block-south-east` | `rook-cephfs-south-east` |
| Hawaii + Guam | `rook-ceph-block-pacific` | `rook-cephfs-pacific` |

Other classes belong to specific institutions' local pools (for example
`rook-cephfs-ucsd`, NVMe, for data that is deleted as soon as the running
computation ends). `kubectl get storageclass` shows the current list.

Run pods near their storage for better I/O:

```yaml
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
            - matchExpressions:
              - key: topology.kubernetes.io/region
                operator: In
                values: ["us-west"]
```

Region values: `kubectl get nodes -L topology.kubernetes.io/region,topology.kubernetes.io/zone`.

## PVC Example

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: shared-<username>
spec:
  storageClassName: rook-cephfs
  accessModes: [ReadWriteMany]
  resources:
    requests:
      storage: 100Gi
```

Volumes created since December 2020 can be expanded by raising
`spec.resources.requests.storage`; older ones need an admin.

## Ceph S3

| Pool | From your machine (HTTPS) | From inside the cluster (HTTP) |
|---|---|---|
| West (default) | `https://s3-west.nrp-nautilus.io` | `http://rook-ceph-rgw-nautiluss3.rook` |
| Central | `https://s3-central.nrp-nautilus.io` | `http://rook-ceph-rgw-centrals3.rook-central` |
| East | `https://s3-east.nrp-nautilus.io` | `http://rook-ceph-rgw-easts3.rook-east` |

Credentials: portal → **User → S3 Tokens** (https://nrp.ai/s3token/).
Store them in `~/.aws/credentials` (a named profile) on your machine, and in a
Secret inside the cluster:

```bash
kubectl create secret generic s3-credentials \
  --from-file=AWS_ACCESS_KEY_ID=./key_id --from-file=AWS_SECRET_ACCESS_KEY=./secret_key
```

then expose it with `envFrom: [{secretRef: {name: s3-credentials}}]`.

Clients:

```bash
aws s3 ls s3://<bucket>/ --endpoint-url https://s3-west.nrp-nautilus.io --profile nrp
rclone copy ./results nrp-s3:<bucket>/results -P   # rclone remote of type s3, provider Ceph
```

The AWS CLI can fail on multipart uploads of files above ~80 MB against this
endpoint; use `rclone` or `s3cmd` for large files. Inside the cluster use the
HTTP endpoint for the same pool, which avoids the public network.

## Getting Files In and Out

Source: https://nrp.ai/documentation/userdocs/storage/move-data/

Never through a ConfigMap or Secret (those live in the cluster's shared etcd
database; large ones have taken the NRP API server down). And never more than
**a couple of megabytes** through `kubectl cp` or `kubectl exec` (`tar`,
`cat`): both go through the API server, whose slow link every user shares.

Pick the first that fits:

| Where the data is | How it gets to the Job |
|---|---|
| A couple of MB or less on the user's machine (settings, a short script, a small input) | `kubectl cp` into a helper pod on a PVC (below) |
| Already online: a web URL, a git repository, a cloud drive, another server | The Job pulls it itself at start: `curl`/`wget`, `git clone`, `rclone` (Google Drive, Dropbox, Box and many more), `scp`/`rsync`. Credentials go in a Secret the user creates from a file |
| On the user's machine, and the user prefers a drag-and-drop folder | NRP Nextcloud (https://nextcloud.nrp-nautilus.io): upload with the web page or the desktop client, then the Job copies it in with `rclone` over WebDAV. New accounts start disabled and are activated through NRP support; for many or large files the docs ask for S3 instead |
| On the user's machine, larger, or results to bring back | Ceph S3 (section above): the user uploads with `rclone` or the AWS CLI, the Job reads and writes the bucket directly, the user downloads the results |

When a task will move more than a couple of MB, ask the user at the start
for an S3 key (https://nrp.ai/s3token/), kept in their local rclone or AWS
profile and in a Secret they create, rather than falling back to `kubectl cp`.
Data already in the cluster moves between volumes with a Job that mounts both
(or `pv-migrate`), not through the user's machine.

### Small files through a helper pod

For a couple of MB at most:

1. Create a CephFS PVC sized for the data (`assets/templates/pvc-cephfs.yaml`;
   the commands below assume it is named `data-<username>`), in the region where
   the Job will run.
2. Start a small helper pod that mounts it, and wait for it:
   ```bash
   kubectl run upload-<username> --restart=Never --image=alpine:3.20 \
     --overrides='{"spec":{"containers":[{"name":"upload","image":"alpine:3.20","command":["sh","-c","sleep 3600"],"volumeMounts":[{"name":"d","mountPath":"/data"}],"resources":{"requests":{"cpu":"100m","memory":"128Mi"},"limits":{"cpu":"100m","memory":"128Mi"}}}],"volumes":[{"name":"d","persistentVolumeClaim":{"claimName":"data-<username>"}}]}}'
   kubectl wait --for=condition=Ready pod/upload-<username> --timeout=5m
   ```
   A `sleep` is allowed in a bare pod (not in a Job); the pod is deleted after
   6 hours anyway.
3. Copy the files in, check them, and delete the helper:
   ```bash
   kubectl cp ./data upload-<username>:/data/
   kubectl exec upload-<username> -- ls -la /data
   kubectl delete pod upload-<username>
   ```
4. Mount the same PVC in the Job (`volumes: [{name: data, persistentVolumeClaim: {claimName: data-<username>}}]`)
   and have it write its results there too.

A short script that is not in git can travel the same way, or be baked into an
image. Anything bigger takes one of the other routes in the table.

## Moving Results Off a Finished Job

The pod's own filesystem is gone after the pod is deleted. Have the Job write
to S3 (the user downloads from the bucket) or to a PVC. Results of a couple
of MB can come back from the PVC through a helper pod and `kubectl cp`; for
more, a pod copies them from the PVC to S3 or to the user's Nextcloud with
`rclone`.
