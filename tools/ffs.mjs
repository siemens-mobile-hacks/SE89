#!/usr/bin/env node
// Files in a fullflash's FFS, with node-sie-ffs (/workspace/node-sie-ffs or $SIE_FFS).
//
//   ffs.mjs read FLASH PATH OUT      copy a file out of the flash (PATH like /Config/japp/a.txt)
//   ffs.mjs install FLASH DIR        write every file under DIR into the flash, DIR/Config/x -> /Config/x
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
    for (const file of walk(a)) {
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
