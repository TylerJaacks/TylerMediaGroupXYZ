# TylerMediaGroupXYZ

## iOS package repository

The flat repository is hosted at `https://tylermediagroup.xyz/repo/`. Its
package index is currently empty; the two tweaks shown on the website are
examples, not installable packages.

To publish real packages, place their `.deb` files in `repo/debs/`, then run
the following from the `repo` directory with `dpkg-scanpackages`, `gzip`, and
`bzip2` installed:

```sh
dpkg-scanpackages -m debs /dev/null > Packages
gzip -c Packages > Packages.gz
bzip2 -c Packages > Packages.bz2
```

Publish the `.deb` files and all three indexes together. This layout follows
the [Example Cydia Repository](https://github.com/MDausch/Example-Cydia-Repository).
