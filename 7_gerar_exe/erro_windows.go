package main

import (
	"syscall"
	"unsafe"
)

// showError mostra uma caixa de mensagem do Windows.
func showError(text string) {
	t, _ := syscall.UTF16PtrFromString(text)
	c, _ := syscall.UTF16PtrFromString("Monitor Installer")
	syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0,
		uintptr(unsafe.Pointer(t)), uintptr(unsafe.Pointer(c)), 0x10)
}
