/*
 * QEMU TCG plugin: log guest stores (or, with loads=on, loads) by virtual address range and/or value.
 *
 *   -plugin memwatch.so[,lo=0xAD209BA8,hi=0xAD209BB8][,val=0x900000[,size=4]][,pc=ADDR][,regs=on[,stack=N]][,loads=on][,max=N][,out=log]
 *
 * One line per store: vaddr size value pc; with regs=on also r0-r12 sp lr and N (default 8) stack words.
 * Used instead of gdb watchpoints, which stall the pmb887x target, and instead of fixed heap
 * addresses, which change between boots.
 */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <glib.h>
#include <qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

static uint64_t lo, hi = UINT64_MAX;
static int64_t want = -1;
static unsigned want_size;
static bool regs;
static bool loads;
static long max_hits = 1000;
static int stack_words = 8;
static uint64_t only_pc;
static long hits;
static FILE *out;
static struct qemu_plugin_register *reg[16];

static uint32_t rd(int i)
{
    GByteArray *b = g_byte_array_new();
    uint32_t v = 0;
    if (reg[i] && qemu_plugin_read_register(reg[i], b) && b->len >= 4)
        memcpy(&v, b->data, 4);
    g_byte_array_free(b, TRUE);
    return v;
}

static void on_mem(unsigned int cpu, qemu_plugin_meminfo_t info, uint64_t vaddr, void *udata)
{
    if (qemu_plugin_mem_is_store(info) == loads || vaddr >= hi)
        return;
    unsigned size = 1u << qemu_plugin_mem_size_shift(info);
    if (vaddr + size <= lo || (want_size && size != want_size))
        return;
    qemu_plugin_mem_value v = qemu_plugin_mem_get_value(info);
    uint64_t val = 0;
    switch (v.type) {
    case QEMU_PLUGIN_MEM_VALUE_U8: val = v.data.u8; break;
    case QEMU_PLUGIN_MEM_VALUE_U16: val = v.data.u16; break;
    case QEMU_PLUGIN_MEM_VALUE_U32: val = v.data.u32; break;
    case QEMU_PLUGIN_MEM_VALUE_U64: val = v.data.u64; break;
    default: break;
    }
    if (want >= 0 && val != (uint64_t)want)
        return;
    if (hits++ >= max_hits)
        return;
    fprintf(out, "%08" PRIx64 " %u %" PRIx64 " pc=%08" PRIx64, vaddr, size, val, (uint64_t)(uintptr_t)udata);
    if (regs) {
        uint32_t sp = rd(13);
        fprintf(out, " r0=%08x r1=%08x r2=%08x r3=%08x", rd(0), rd(1), rd(2), rd(3));
        for (int i = 4; i <= 12; i++)
            fprintf(out, " r%d=%08x", i, rd(i));
        fprintf(out, " sp=%08x lr=%08x stack:", sp, rd(14));
        GByteArray *b = g_byte_array_new();
        if (qemu_plugin_read_memory_vaddr(sp, b, 4 * stack_words))
            for (int i = 0; i < stack_words; i++)
                fprintf(out, " %08x", ((uint32_t *)b->data)[i]);
        g_byte_array_free(b, TRUE);
    }
    fputc('\n', out);
    fflush(out);
}

static void on_tb(struct qemu_plugin_tb *tb, void *userdata)
{
    size_t n = qemu_plugin_tb_n_insns(tb);
    for (size_t i = 0; i < n; i++) {
        struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
        uint64_t pc = qemu_plugin_insn_vaddr(insn);
        if (only_pc && pc != only_pc)
            continue;
        qemu_plugin_register_vcpu_mem_cb(insn, on_mem, regs ? QEMU_PLUGIN_CB_R_REGS : QEMU_PLUGIN_CB_NO_REGS,
                                         loads ? QEMU_PLUGIN_MEM_R : QEMU_PLUGIN_MEM_W, (void *)(uintptr_t)pc);
    }
}

static void on_vcpu_init(unsigned int vcpu, void *userdata)
{
    GArray *a = qemu_plugin_get_registers();
    for (guint i = 0; i < a->len; i++) {
        qemu_plugin_reg_descriptor *d = &g_array_index(a, qemu_plugin_reg_descriptor, i);
        int n = -1;
        if (!strcmp(d->name, "sp"))
            n = 13;
        else if (!strcmp(d->name, "lr"))
            n = 14;
        else if (d->name[0] == 'r' && d->name[1] >= '0' && d->name[1] <= '9')
            n = atoi(d->name + 1);
        if (n >= 0 && n < 16 && !reg[n])
            reg[n] = d->handle;
    }
    g_array_free(a, TRUE);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv)
{
    const char *path = NULL;
    for (int i = 0; i < argc; i++) {
        char *eq = strchr(argv[i], '=');
        if (!eq)
            continue;
        if (!strncmp(argv[i], "lo=", 3))
            lo = strtoull(eq + 1, NULL, 0);
        else if (!strncmp(argv[i], "hi=", 3))
            hi = strtoull(eq + 1, NULL, 0);
        else if (!strncmp(argv[i], "val=", 4))
            want = strtoll(eq + 1, NULL, 0);
        else if (!strncmp(argv[i], "size=", 5))
            want_size = strtoul(eq + 1, NULL, 0);
        else if (!strncmp(argv[i], "regs=", 5))
            regs = !strcmp(eq + 1, "on");
        else if (!strncmp(argv[i], "loads=", 6))
            loads = !strcmp(eq + 1, "on");
        else if (!strncmp(argv[i], "max=", 4))
            max_hits = strtol(eq + 1, NULL, 0);
        else if (!strncmp(argv[i], "pc=", 3))
            only_pc = strtoull(eq + 1, NULL, 0);
        else if (!strncmp(argv[i], "stack=", 6))
            stack_words = atoi(eq + 1);
        else if (!strncmp(argv[i], "out=", 4))
            path = eq + 1;
    }
    out = path ? fopen(path, "w") : stderr;
    if (!out || hi <= lo || (lo == 0 && hi == UINT64_MAX && want < 0 && !only_pc)) {
        fprintf(stderr, "memwatch: need an address range or val=, and a writable out=\n");
        return -1;
    }
    if (regs)
        qemu_plugin_register_vcpu_init_cb(id, on_vcpu_init, NULL);
    qemu_plugin_register_vcpu_tb_trans_cb(id, on_tb, NULL);
    return 0;
}
