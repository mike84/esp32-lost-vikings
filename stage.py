from pathlib import Path
import re, shutil, subprocess
src=engine/"src/sdl"
out=main
out.mkdir(exist_ok=True)
assert subprocess.check_output(["git","-C",src,"rev-parse","HEAD"]).strip()==b"56e950d8c3b1cbc1ab57155dd69dbc5e15d620f2"
# Drop the desktop presenter, editor and verification paths. The cabinet
# scans the original VGA plane directly, without wide-screen draw lists.
def replace_body(s, name, body=""):
    m=re.search(r"(?m)^[\w *\"]+\b"+name+r"\([^;{}]*\)\s*\{",s)
    assert m,name
    return s[:m.end()]+"\n"+body+"\n"+s[s.index("\n}",m.end()):]
for name in ["v2_vm","v2_render_funcs","v2_gamestate","v2_hash_hot"]:
    s=(src/(name+".cpp")).read_text(encoding="utf8")
    s=s.replace('getenv("V2_START_LEVEL")','"0"')
    s=re.sub(r'(?<![\w:])getenv\("[^"]*"\)', '((const char*)nullptr)', s)
    # Omit the upstream desktop traces from the serial console.
    s=re.sub(r'(?<![\w:])(f?printf)\(',r'lv_quiet(',s)
    s='#define lv_quiet(...) (0)\n'+s
    s=s.replace('uint8_t v2_vga[65536 * 4];','uint8_t *v2_vga;')
    if name=="v2_gamestate":
        s=s.replace("uint8_t* v2_gs_route[0x10000];","uint8_t** lv_route;")
        s=s.replace("v2_gs_route[","lv_route[")
    if name=="v2_vm":
        entry="        v2_run_pause_entry(shadow);"
        assert s.count(entry)==1
        s=s.replace(entry,entry+"""
        extern bool lv_inventory_open;
        struct InventoryScope {
            InventoryScope(){lv_inventory_open=true;}
            ~InventoryScope(){lv_inventory_open=false;}
        } inventory_scope;""")

        for f in ["v2_parallax_load","v2_compare_phase_snap","v2_postvm_check_hash","v2_verify_render_buf","v2_ui_service","v2_record_orig_phase_snap","v2_patch_all_snaps_input"]:
            s=replace_body(s,f)
        s=replace_body(s,"v2_open_data_dat",'    return fopen("/card/roms/dos/The Lost Vikings (Native).img","rb");')
        s=s.replace('fopen("ds_static.bin"', 'fopen("/card/roms/dos/lv_ds.bin"')
        s=s.replace("if (cnt < V2_VM_TRACE_MAX)", "if (false)")
        s=s.replace("v2_frame_delay_sleep(novsync != 0);","").replace("if (seq[i] == V2_PHASE_RENDER1) v2_frame_delay_note_render1();","")
        s+='\nextern "C" void lv_run(uint8_t *buf){v2_set_m2c_base(buf);v2_vm_init_shadow_early(0);v2_run_animation_vm(0);v2_game_thread_func();}\n'
        # The cabinet reads the original VGA pages. Skip duplicate desktop
        # drawing passes and the full-segment debug comparison per tick.
        s=s.replace("v2_gs_evac_check(v2_vm_shadow_ds);","")
        s=re.sub(r"\bv2_draw_(?:tiles|ui|flagged_tiles|sprites|sprites_late)\(v2_current_ds_val\);","(void)0;",s)
        # Allocate the DOS segments only when this engine is running.
        init=[]
        def segment(m):
            key,size=m.groups()
            init.append(f"lv_{key} = new uint8_t[1][{size}]();")
            return f"static uint8_t (*lv_{key})[{size}];\n#define {key} (*lv_{key})\n"
        s=re.sub(r"(?m)^static uint8_t (v2_vm_shadow_(?:tilemap|tilegfx|animdata|gs|gs_tiledata|sound|chunk)|v2_sprite_shadow|v2_115d2_snapshot)\[([^\]]+)\];",segment,s)
        assert len(init)==9
        s=s.replace("{v2_set_m2c_base(buf);","{"+"".join(init)+"v2_set_m2c_base(buf);")
        s=s.replace("static uint8_t v2_vm_shadow_ds[","alignas(4) static uint8_t v2_vm_shadow_ds[")
        s=s.replace("uint8_t v2_vm_shadow_fs[V2_FS_SHADOW_SIZE];","alignas(4) uint8_t v2_vm_shadow_fs[V2_FS_SHADOW_SIZE];")
        s=s.replace("if (gs_rt && v2_vm_shadow_ds)", "if (false)")
        s=s.replace("if (v2_assets_on())","if (false)")
    if name=="v2_render_funcs":
        s=s.replace("v2_tls_vga_bg : v2_vga_bg;", "v2_tls_vga_bg : v2_vga;")
        # VGA plane writes suffice at 320x200. Omit duplicate background
        # and test coverage stores, retaining forward-copy wrap semantics.
        s=replace_body(s,"v2_vga_w","    v2_vga[(addr & 65535u)*4+(plane&3u)] = val;")
        a=s.index("{",s.index("void v2_vga_copy_span("))
        b=s.index("    uint32_t ds_end =",a)
        s=s[:a+1]+"\n"+s[b:]
        s=re.sub(r"(?m)^ *(?:mem(?:set|move)\(v2_vga_cov|v2_vga_cov\[dl\]|for .*memset\(v2_vga_bg).*\n","",s)

        s=replace_body(s,"v2_swap_render_buf","    if (v2_vm_in_frame) v2_flip_notify();")
        for f in ["v2_page_list_erase_cells","v2_page_lists_erase_cells_all","v2_compose_page","v2_page_list_draw","v2_page_list_glyph","v2_page_list_fgtile","v2_page_list_clear","v2_page_lists_clear_all","v2_page_tile_set","v2_page_tile_set_all","v2_page_lists_black","v2_page_cells_copy_begin","v2_page_cells_copy_span","v2_page_cells_copy_end","v2_strip_record"]:
            s=replace_body(s,f)
        s=s.replace("if (!v2_tls_presenter && v2_frame_draws.n < 256)", "if (false)").replace("if (!v2_tls_presenter) v2_frame_draws.n = 0;", "")
    target=out/(name+".cpp")
    if not target.exists() or target.read_text(encoding="utf8")!=s: target.write_text(s,encoding="utf8")

from sound import prepare_sound
prepare_sound(src,out)

# Single-player cabinet backend inside the existing DOS/Jazz application.
shutil.copyfile(Path(__file__).with_name("backend.cpp"),out/"lv_backend.cpp")
