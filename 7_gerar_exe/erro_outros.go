//go:build !windows

package main

import "fmt"

// showError fora do Windows (usada apenas em testes).
func showError(text string) { fmt.Println(text) }
