// Monitor Installer: extrai o Python e os scripts embutidos e abre o assistente de instalacao.
package main

import (
	"archive/zip"
	"bytes"
	_ "embed"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

//go:embed payload.zip
var payload []byte

// extract descompacta o pacote embutido na pasta temporaria.
func extract(dest string) error {
	r, err := zip.NewReader(bytes.NewReader(payload), int64(len(payload)))
	if err != nil {
		return err
	}
	for _, f := range r.File {
		name := filepath.FromSlash(f.Name)
		if !filepath.IsLocal(name) {
			return fmt.Errorf("caminho invalido no pacote: %s", f.Name)
		}
		target := filepath.Join(dest, name)
		if f.FileInfo().IsDir() {
			if err := os.MkdirAll(target, 0o755); err != nil {
				return err
			}
			continue
		}
		if err := os.MkdirAll(filepath.Dir(target), 0o755); err != nil {
			return err
		}
		if err := writeFile(f, target); err != nil {
			return err
		}
	}
	return nil
}

// writeFile grava um arquivo do pacote.
func writeFile(f *zip.File, target string) error {
	in, err := f.Open()
	if err != nil {
		return err
	}
	defer in.Close()
	out, err := os.OpenFile(target, os.O_CREATE|os.O_WRONLY|os.O_EXCL, 0o755)
	if err != nil {
		return err
	}
	_, err = io.Copy(out, in)
	if cerr := out.Close(); err == nil {
		err = cerr
	}
	return err
}

// run extrai, abre o assistente em Python, espera fechar e apaga a pasta temporaria.
func run() error {
	dir, err := os.MkdirTemp("", "MonitorInstaller-")
	if err != nil {
		return err
	}
	defer func() {
		for i := 0; i < 10 && os.RemoveAll(dir) != nil; i++ {
			time.Sleep(500 * time.Millisecond)
		}
	}()
	if err := extract(dir); err != nil {
		return fmt.Errorf("nao foi possivel extrair os arquivos: %w", err)
	}
	logPath := filepath.Join(dir, "erro.txt")
	log, err := os.Create(logPath)
	if err != nil {
		return err
	}
	args := []string{"-E", "-s", filepath.Join(dir, "app", "instalador.pyw")}
	cmd := exec.Command(filepath.Join(dir, "runtime", "pythonw.exe"), append(args, os.Args[1:]...)...)
	cmd.Dir = dir
	cmd.Stderr = log
	err = cmd.Run()
	log.Close()
	if err != nil {
		text, _ := os.ReadFile(logPath)
		msg := strings.TrimSpace(string(text))
		if len(msg) > 900 {
			msg = msg[len(msg)-900:]
		}
		return fmt.Errorf("o instalador nao pode ser aberto (%v)\n\n%s", err, msg)
	}
	return nil
}

// main executa tudo e mostra uma mensagem se algo falhar.
func main() {
	if err := run(); err != nil {
		showError(err.Error())
		os.Exit(1)
	}
}
