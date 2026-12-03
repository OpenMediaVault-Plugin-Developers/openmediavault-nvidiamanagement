## What and why

<!-- What does this change, and what problem does it solve? -->

## Tested on

<!-- "Unit tests only", or the GPU model, driver version, OMV version and
what you checked (the Overview tab, a container on the Programs tab, a
notification...). Leave out host names, IP addresses, GPU serial numbers
and UUIDs. -->

## Checklist

- [ ] `make test` passes
- [ ] Every new RPC method checks for the administrator role
- [ ] Every argument to `\OMV\System\Process` goes through `escapeshellarg()`
- [ ] Program and container names only in plain columns, never in a
      template or grid
- [ ] The daemon still only reads: it changes no GPU setting
- [ ] New config fields: version bumped in `debian/changelog` and a confdb
      migration added
- [ ] Settings in the UI are clicks in plain words, not free text
- [ ] README updated if behaviour changed
