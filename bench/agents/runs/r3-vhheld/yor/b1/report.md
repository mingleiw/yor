TASK w01 STATUS: DONE
TASK w02 STATUS: DONE
TASK w03 STATUS: DONE
TASK w04 STATUS: DONE
BUGS_CAUGHT: 1
w03, yor parser/checker (no-shadowing rule, raised when loading the file to test it), the card-validation loop and the hand loop both declared a local named `x`; renamed the validation variable to `cd`.
