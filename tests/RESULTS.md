| test | stop | instr | cycles | CPI | final PC | RTL = model | hand values |
|---|---|---|---|---|---|---|---|
| hh_program (../program.hex) | halt | 18 | 70 | 3.889 | `0000004c` | yes | - |
| t_alu | halt | 32 | 126 | 3.938 | `00000080` | yes | yes |
| t_branch | halt | 206 | 752 | 3.650 | `000000c0` | yes | yes |
| t_fault_illegal | fault | 2 | 6 | 3.000 | `00000008` | yes | - |
| t_fault_jr | fault | 2 | 6 | 3.000 | `00000008` | yes | - |
| t_mem | halt | 35 | 153 | 4.371 | `0000008c` | yes | yes |
| t_muldiv | halt | 33 | 204 | 6.182 | `00000084` | yes | yes |
