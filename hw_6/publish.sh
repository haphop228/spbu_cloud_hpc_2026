#!/bin/sh
# Both CI systems pass the two tested OCI archives in the working directory.
set -eu

if [ "${GITHUB_ACTIONS:-}" = true ]; then
    [ "$GITHUB_EVENT_NAME" = workflow_dispatch ] && [ "$GITHUB_REF" = refs/heads/main ] || {
        echo "Run the release workflow manually from main." >&2
        exit 1
    }
    commit=${GITHUB_SHA:?Missing commit SHA}
    pipeline="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
    : "${DOCKERHUB_USERNAME:?Set the Docker ID in the workflow}"
    : "${DOCKERHUB_TOKEN:?Add DOCKERHUB_TOKEN to GitHub Actions secrets}"
else
    commit=${CI_COMMIT_SHA:?Missing commit SHA}
    pipeline=$CI_PIPELINE_URL
    [ "${CI_COMMIT_BRANCH:-}" = "${CI_DEFAULT_BRANCH:?Missing default branch}" ] || {
        echo "Only the default branch can publish." >&2
        exit 1
    }
fi
test -s cloudcalc.tar && test -s postgres.tar || {
    echo "Both image archives are required." >&2
    exit 1
}

if [ -n "${DOCKERHUB_USERNAME:-}" ] || [ -n "${DOCKERHUB_TOKEN:-}" ]; then
    : "${DOCKERHUB_USERNAME:?Set the Docker ID in GitLab CI/CD variables}"
    : "${DOCKERHUB_TOKEN:?Set a protected Docker Hub token in GitLab CI/CD variables}"
    [ "${GITHUB_ACTIONS:-}" = true ] || [ "${CI_COMMIT_REF_PROTECTED:-}" = true ] || {
        echo "Docker Hub releases require a protected branch." >&2
        exit 1
    }
    registry=docker.io
    name="$DOCKERHUB_USERNAME/spbu-cloudcalc-2026"
    image="$registry/$name"
    page="https://hub.docker.com/r/$name/tags"
    printf '%s' "$DOCKERHUB_TOKEN" | skopeo login --username "$DOCKERHUB_USERNAME" --password-stdin "$registry"
else
    registry=$CI_REGISTRY
    image=$CI_REGISTRY_IMAGE
    page="$CI_PROJECT_URL/-/container_registry"
    printf '%s' "$CI_REGISTRY_PASSWORD" | skopeo login --username "$CI_REGISTRY_USER" --password-stdin "$registry"
fi
trap 'skopeo logout "$registry"' EXIT

copy_image() {
    skopeo copy --all "oci-archive:$1" "docker://$image:$2"
}

verify_tags() {
    commit_digest=$(skopeo inspect --format '{{.Digest}}' "docker://$image:$1")
    latest_digest=$(skopeo inspect --format '{{.Digest}}' "docker://$image:$2")
    if [ -z "$commit_digest" ] || [ "$commit_digest" != "$latest_digest" ]; then
        echo "Digest mismatch for $1 and $2" >&2
        exit 1
    fi
    printf '%s:%s = %s (%s)\n' "$image" "$1" "$2" "$commit_digest"
}

# Upload both immutable-by-convention tags before updating the moving tags.
copy_image cloudcalc.tar "$commit"
copy_image postgres.tar "db-$commit"
copy_image cloudcalc.tar latest
copy_image postgres.tar db-latest
verify_tags "$commit" latest
verify_tags "db-$commit" db-latest
printf '%s\n' "$pipeline" "$page"
if [ "${GITHUB_ACTIONS:-}" = true ]; then
    printf 'Published `%s` and `db-%s` for AMD64 and ARM64. [Docker Hub](%s)\n' \
        "$commit" "$commit" "$page" >> "$GITHUB_STEP_SUMMARY"
fi
