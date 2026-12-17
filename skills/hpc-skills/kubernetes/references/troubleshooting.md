# Troubleshooting Kubernetes Workloads

Work from the outside in: the Job, then its pods, then the containers.

---

## The Debugging Trio

```bash
kubectl describe pod <pod>                                          # state, scheduling, last events
kubectl get events --sort-by=.metadata.creationTimestamp | tail -20 # namespace timeline
kubectl logs <pod> [-c <container>]                                 # output (a failed Job pod keeps its log)
```

`--previous` shows the container instance before the last restart. Use it for
`CrashLoopBackOff`; a Job pod with `restartPolicy: Never` is never restarted, so
it has no previous instance and plain `kubectl logs` is the right command.

For a Job:

```bash
kubectl describe job <job>                         # conditions: Complete, Failed, reason
kubectl get pods -l job-name=<job> -o wide         # every attempt, node, restarts
kubectl logs -l job-name=<job> --prefix --tail=-1  # full output of every attempt, labeled by pod
```

With a label selector `kubectl logs` shows only the last 10 lines of each pod
unless `--tail` is given.

---

## Pod Stuck in Pending

Read the `Events` section of `kubectl describe pod`.

| Event message | Meaning | Fix |
|---|---|---|
| `Insufficient cpu` / `Insufficient memory` | No node has that much free | Lower requests or wait |
| `Insufficient nvidia.com/gpu` | No free GPU of that kind | Wait, request fewer, or relax the GPU type |
| `didn't match Pod's node affinity/selector` | Affinity excludes every node with room | Check label values: `kubectl get nodes -L <key>` |
| `had untolerated taint` | Node is reserved or set aside | Tolerate that one taint by its `key`, and only if you are allowed to use those nodes. Never a key-less `operator: Exists`, which tolerates every taint |
| `exceeded quota` | Namespace ResourceQuota reached | `kubectl describe resourcequota`; delete other workloads or ask for quota |
| `persistentvolumeclaim … not found` / `unbound` | PVC missing or still provisioning | `kubectl get pvc` |
| `Multi-Attach error` | A `ReadWriteOnce` volume is in use on another node | Stop the other pod |

`Pending` with `ContainerCreating` means it is scheduled and still pulling the
image or mounting volumes; large images can take minutes.

---

## Pod Fails or Restarts

| State / reason | Meaning | Fix |
|---|---|---|
| `ErrImagePull`, `ImagePullBackOff` | Image name, tag or registry auth is wrong | Fix the image; add `imagePullSecrets` |
| `CrashLoopBackOff` | Container keeps exiting | `kubectl logs --previous` |
| `OOMKilled`, exit code 137 | Exceeded memory limit | Raise memory, reduce batch size |
| Exit code 1 / 2 | Application error | Logs |
| Exit code 126 / 127 | Command not executable / not found in the image | Check `command` and the image |
| Exit code 143 | Terminated (SIGTERM): deleted, preempted, or deadline | `kubectl describe`; check `activeDeadlineSeconds` |
| `Evicted` | Node ran out of memory or disk | Request realistic memory; use a volume instead of the container filesystem |
| `CreateContainerConfigError` | Missing ConfigMap/Secret key | `kubectl describe pod`; create the object |

---

## Apply Rejected

```
Error from server (Forbidden): admission webhook "..." denied the request: ...
```

A cluster policy (often Gatekeeper or Kyverno) rejected the manifest. The
message names the rule: missing requests or limits, limits too far above
requests, a forbidden image, a GPU in a Deployment. Fix the manifest; do not
retry unchanged.

```
The ConfigMap "..." is invalid: []: Too long: must have at most 1048576 bytes
The ConfigMap "..." is invalid: metadata.annotations: Too long: must have at most 262144 bytes
etcdserver: request is too large
```

The object holds code or data. These limits protect etcd, the database the
whole control plane shares; do not get around them by splitting the file,
switching from `apply` to `create`, or using `--server-side`. Move the content
out of the ConfigMap: code into git (clone it in an init container) or an
image, data into S3 (or onto a PVC through a helper pod if it is a couple of
MB at most). See
`storage-and-data.md` → "Moving Data".

```
Error from server (Forbidden): jobs.batch is forbidden: User "..." cannot create resource ...
```

RBAC: wrong namespace, or no role there. `kubectl auth can-i create jobs -n <ns>`.

---

## Job Never Finishes

- The command does not exit (a server, `sleep`, waiting on input). Fix the command.
- A retry loop: `backoffLimit` high and the pod keeps failing. Check `kubectl get pods -l job-name=<job>`.
- `parallelism` too low for `completions`. `kubectl describe job` shows active, succeeded, failed counts.

Set `activeDeadlineSeconds` so a stuck Job ends on its own.

---

## Authentication

- `Unauthorized` or a browser login prompt on every command: the OIDC token
  expired. Most kubeconfigs refresh it on the next command; follow the site's
  instructions to clear the token cache if it keeps failing.
- `kubectl config get-contexts` shows which cluster and namespace you are using.
