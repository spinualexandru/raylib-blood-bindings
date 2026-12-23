; PLASMA, an original 512-byte Intel 8080 cartridge.
; Rebuild in this directory with asm80 1.11.14
;   asm80 -n -m I8080 -t bin -o plasma.rom plasma.asm
;
; Defend the left edge from seven drifting cells. The host supplies RST 1
; at 60 Hz and port 1 switches (up=1, down=2, fire=4). Video hardware reads
; the object list in RAM. Port 2 latches remaining shields for the HUD.
; Sprite positions are centers on a 208 by 130 raster. No score, collisions,
; weapon cooldown, cell movement or spawning run on the host.

        .binfrom 0
        .binto 511
PLAYER  equ 2000h
LIVES   equ 2001h
SCORE   equ 2002h       ; 16-bit count of destroyed cells
TICKS   equ 2004h
COOL    equ 2005h
SEED    equ 2006h
FLASH   equ 2007h
SPEED   equ 2008h
BURSTX  equ 2009h
BURSTY  equ 200ah
BURST   equ 200bh
SHOTS   equ 2010h       ; four x,y records, x=0 means inactive
CELLS   equ 2020h       ; seven x,y records

        org 0
        jmp boot
        org 8
        ret             ; acknowledge vertical blank
boot:   lxi sp,4000h
        lxi h,PLAYER
        lxi d,initial
        mvi b,46
copy:   ldax d
        mov m,a
        inx h
        inx d
        dcr b
        jnz copy
sync:   lda LIVES
        out 2
        ei
        hlt
        ora a
        jz sync         ; freeze on game over until hardware reset
        lxi h,TICKS
        inr m
        lxi h,FLASH
        call decay
        lxi h,BURST
        call decay
        lxi h,COOL
        call decay

; Move the ship, then advance every bolt. Held fire reuses a free slot.
        in 1
        mov b,a
        lxi h,PLAYER
        ani 1
        jz down
        mov a,m
        cpi 24
        jc down
        dcr m
down:   mov a,b
        ani 2
        jz bolts
        mov a,m
        cpi 102
        jnc bolts
        inr m
bolts:  lxi h,SHOTS
bolt:   mov a,m
        ora a
        jz shoot
        adi 4
        cpi 207
        jc save
        xra a
save:   mov m,a
        jmp nextshot
shoot:  mov a,b
        ani 4
        jz nextshot
        lda COOL
        ora a
        jnz nextshot
        mvi m,42
        inx h
        lda PLAYER
        mov m,a
        dcx h
        mvi a,12
        sta COOL
nextshot:
        inx h
        inx h
        mov a,l
        cpi 18h
        jnz bolt

; Increase speed from 30 to 45 to 60 pixels/second at 8 and 20 kills.
        lda SCORE+1
        ora a
        jnz fast
        lda SCORE
        cpi 20
        jnc fast
        cpi 8
        lda TICKS
        jnc medium
        ani 1
        jmp rate
medium: ani 3
        jmp rate
fast:   mvi a,1
rate:   sta SPEED
        lxi h,CELLS
cell:   mov a,m
        cpi 10
        jc breach
        lda SPEED
        ora a
        jz drift
        dcr m
drift:  mov b,m
        inx h
        lda TICKS
        ani 7
        jnz check
        lda TICKS
        ani 64
        jz fall
        dcr m
        jmp check
fall:   inr m
check:  mov c,m
        dcx h
        push h
        call hit
        pop h
        jnc advance
        mov a,b
        sta BURSTX
        mov a,c
        sta BURSTY
        mvi a,14
        sta BURST
        push h
        lhld SCORE
        inx h
        shld SCORE
        pop h
        jmp spawn
breach: lda LIVES
        dcr a
        sta LIVES
        jz sync
        mvi a,10
        sta FLASH

; A full-period 8-bit LCG staggers new arrivals off the right edge.
spawn:  lda SEED
        mov b,a
        add a
        add a
        add b
        inr a
        sta SEED
        ani 31
        adi 213
        mov m,a
        inx h
        lda SEED
        rrc
        rrc
        ani 63
        adi 32
        mov m,a
        dcx h
advance:
        inx h
        inx h
        mov a,l
        cpi 2eh
        jnz cell
        jmp sync

; BC holds the cell center. Return carry set on a hit and remove one bolt.
hit:    lxi h,SHOTS
probe:  mov a,m
        ora a
        jz miss
        sub b
        adi 7
        cpi 15
        jnc miss
        inx h
        mov a,m
        dcx h
        sub c
        adi 6
        cpi 13
        jnc miss
        mvi m,0
        stc
        ret
miss:   inx h
        inx h
        mov a,l
        cpi 18h
        jnz probe
        ora a
        ret

decay:  mov a,m
        ora a
        rz
        dcr m
        ret

initial:
        db 65,3,0,0,0,0,217,0,0,0,0,0,0,0,0,0
        db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
        db 71,73,93,33,117,91,143,54,164,82,188,28,219,66
