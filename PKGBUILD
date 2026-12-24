#!/bin/bash

# Maintainer: the_ham_lord <you@example.com>
pkgname=shit
pkgver=0.1.0
pkgrel=1
pkgdesc="Arch-friendly command line typo and error corrector"
arch=('any')
url="https://github.com/hamBuilder/shit"
git add PKGBUILD
git commit -m "https://github.com/hamBuilder/shit"
git push
license=('MIT')
depends=('python' 'bash')
install="$pkgname.install"
source=("shit-core.py" "shit.sh")
sha256sums=('SKIP' 'SKIP')

package() {
    install -Dm755 "$srcdir/shit-core.py" "$pkgdir/usr/share/$pkgname/shit-core.py"
    install -Dm644 "$srcdir/shit.sh" "$pkgdir/usr/share/$pkgname/shit.sh"
}
