proc dump_mt7620_flash {
    {outfile "mt7620_0xbc000000_8m.bin"}
    {start_addr 0xbc000000}
    {total_size 0x800000}
} {
    set st [mt7620.cpu0 curstate]
    if {$st ne "halted"} {
        echo "Target state is '$st' — run 'halt' first."
        return
    }

    set old_level [debug_level]
    debug_level -1
    catch {log_output /dev/null}

    echo [format "Dumping 0x%x bytes from 0x%08x -> %s" $total_size $start_addr $outfile]
    dump_image $outfile $start_addr $total_size

    catch {log_output stdout}
    debug_level $old_level

    echo "Done."
}
