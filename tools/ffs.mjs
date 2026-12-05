#!/usr/bin/env node
// Files in a fullflash's FFS, with node-sie-ffs (/workspace/node-sie-ffs or $SIE_FFS).
//
//   ffs.mjs read FLASH PATH OUT      copy a file out of the flash (PATH like /Config/japp/a.txt)
//   ffs.mjs install FLASH DIR        delete the files DIR/delete.txt lists, then write every file under
//                                    DIR/<Data|Cache|Config> into the flash, DIR/Config/x -> /Config/x
//
// delete.txt: one path per line (/Data/Themes/a.sdt); empty lines and lines starting with # are skipped.
// A listed file that is not in the flash is skipped (the EL71 2022 flash has no DeepBlue.sdt).
//
// The partitions are named as the phone's drives: Data (0:, FFS_0), Cache (1:, FFS_1), Config (2:, FFS_2).
import fs from "node:fs";
import path from "node:path";

const lib = process.env.SIE_FFS ?? "/workspace/node-sie-ffs/dist/index.js";
const { FFS } = await import(lib);
const [cmd, flash, a, b] = process.argv.slice(2);

function walk(dir) {
    return fs.readdirSync(dir, { withFileTypes: true }).flatMap(e =>
        e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]);
}

const ffs = FFS.open(fs.readFileSync(flash), { strict: false });
if (cmd === "read") {
    fs.writeFileSync(b, ffs.readFile(a));
} else if (cmd === "install") {
    const list = path.join(a, "delete.txt");
    const gone = fs.existsSync(list) ? fs.readFileSync(list, "utf8").split(/\r?\n/).map(l => l.trim()).filter(l => l && !l.startsWith("#")) : [];
    for (const target of gone) {
        if (!ffs.exists(target)) {
            console.log(`not in the flash: ${target}`);
            continue;
        }
        ffs.remove(target);
        console.log(`deleted ${target}`);
    }
    const roots = ["Data", "Cache", "Config"].map(p => path.join(a, p)).filter(p => fs.existsSync(p));
    for (const file of roots.flatMap(walk)) {
        const target = "/" + path.relative(a, file).split(path.sep).join("/");
        const parts = target.split("/");
        for (let i = 3; i < parts.length; i++) {
            const d = parts.slice(0, i).join("/");
            if (!ffs.exists(d))
                ffs.mkdir(d);
        }
        const old = ffs.stat(target);
        ffs.writeFile(target, fs.readFileSync(file), old?.timestamp ?? new Date());
        console.log(`installed ${target}`);
    }
    fs.writeFileSync(flash, ffs.save());
} else {
    console.error("usage: ffs.mjs read FLASH PATH OUT | install FLASH DIR");
    process.exit(2);
}
