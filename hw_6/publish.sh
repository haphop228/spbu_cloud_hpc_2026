#!/bin/sh
# GitLab supplies the OCI archives from the build job in the checkout root.
set -eu

: "${CI_COMMIT_SHA:?Missing commit SHA}"
: "${CI_DEFAULT_BRANCH:?Missing default branch}"
[ "${CI_COMMIT_BRANCH:-}" = "$CI_DEFAULT_BRANCH" ] || {
    echo "Only the default branch can publish." >&2
    exit 1
}
test -s cloudcalc.tar && test -s postgres.tar || {
    echo "Both image archives are required." >&2
    exit 1
}

if [ -n "${DOCKERHUB_USERNAME:-}" ] || [ -n "${DOCKERHUB_TOKEN:-}" ]; then
    : "${DOCKERHUB_USERNAME:?Set the Docker ID in GitLab CI/CD variables}"
    : "${DOCKERHUB_TOKEN:?Set a protected Docker Hub token in GitLab CI/CD variables}"
    [ "${CI_COMMIT_REF_PROTECTED:-}" = true ] || {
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
    skopeo copy "oci-archive:$1" "docker://$image:$2"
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
copy_image cloudcalc.tar "$CI_COMMIT_SHA"
copy_image postgres.tar "db-$CI_COMMIT_SHA"
copy_image cloudcalc.tar latest
copy_image postgres.tar db-latest
verify_tags "$CI_COMMIT_SHA" latest
verify_tags "db-$CI_COMMIT_SHA" db-latest
printf '%s\n' "$CI_PIPELINE_URL" "$page"
