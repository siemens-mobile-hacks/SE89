/*
 * QEMU TCG plugin: log every translation block when it is first translated (vaddr, instruction count).
 *
 *   -plugin newcode.so,out=log
 *
 * Code first run after an action (a key press) shows up as new lines at the end of the log.
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <glib.h>
#include <qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

static FILE *out;
static GHashTable *seen;

static void on_tb(struct qemu_plugin_tb *tb, void *userdata)
{
    uint64_t pc = qemu_plugin_tb_vaddr(tb);
    if (g_hash_table_contains(seen, GSIZE_TO_POINTER(pc)))
        return;
    g_hash_table_add(seen, GSIZE_TO_POINTER(pc));
    fprintf(out, "%08" PRIx64 " %zu\n", pc, qemu_plugin_tb_n_insns(tb));
    fflush(out);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv)
{
    const char *path = NULL;
    for (int i = 0; i < argc; i++)
        if (!strncmp(argv[i], "out=", 4))
            path = argv[i] + 4;
    out = path ? fopen(path, "w") : stderr;
    if (!out)
        return -1;
    seen = g_hash_table_new(NULL, NULL);
    qemu_plugin_register_vcpu_tb_trans_cb(id, on_tb, NULL);
    return 0;
}
