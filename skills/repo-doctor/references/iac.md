# Infrastructure as code

Read this when discovery lists infrastructure files, container files, deploy docs, or `unmanaged-infrastructure-language`. Writing files is allowed in a fix mode. Applying them to a live account is not, unless the user explicitly authorized that exact command.

## Look for

- README or shell steps that create cloud resources by hand or by a one-off CLI invocation.
- A container or compose file that is the only definition of production, with secrets baked into the image or `latest` as the base.
- Terraform, OpenTofu, Pulumi, CloudFormation, CDK, Bicep, Ansible, Helm, or Kubernetes manifests that exist but do not match the documented deploy steps.
- State files, `.terraform`, or kubeconfigs committed to the tree.
- A change that would rename, replace, or destroy a stateful resource.

## Choose a tool

Use the tool the repository already uses. If it has none:

- A local or single-host app needs a reviewed Dockerfile or compose file, not a cloud account.
- A cloud resource that the docs already create by hand should be described with one declarative tool. Prefer the tool already implied by the cloud and the language. Pick one. Do not add Terraform and Pulumi and a shell script that does the same thing.
- A library with no deploy story does not need infrastructure. Do not invent any.

OpenTofu and Terraform share the HCL layout. If the repo does not already choose one, do not add a second CLI requirement. Say which one you wrote for.

## Safety

Never run apply, destroy, up, or a create command against a real account unless the user explicitly authorized that command in this conversation. `terraform validate`, `tofu validate`, `pulumi preview`, `kubectl diff`, and `helm template` are acceptable only when you know they do not create resources. If you are not sure the command is read-only, do not run it, and record `not-run`.

Do not migrate state. Do not commit state, plan files that contain secrets, or provider credentials. A variable should be an input, not a copied access key.

Cost work means deleting unused definitions in git. It does not mean shutting down a live resource.

## Drift

Name the file that is the source of truth after your change. If you cannot read the live account, say that drift against production was not checked. Document the remaining manual step instead of pretending the new file already matches production.

## Verify

A formatter or validator for the tool, when the binary exists. A dry render when it cannot create resources. The README deploy section must match the command you actually validated.
