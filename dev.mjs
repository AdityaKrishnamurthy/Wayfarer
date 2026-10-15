import { spawn, spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('.', import.meta.url))
const backend = join(root, 'backend')
const frontend = join(root, 'frontend')
const windows = process.platform === 'win32'
const venv = join(backend, '.venv')
const python = windows ? join(venv, 'Scripts', 'python.exe') : join(venv, 'bin', 'python')
const vite = join(frontend, 'node_modules', 'vite', 'bin', 'vite.js')

function setup(command, args, cwd) {
  const result = spawnSync(command, args, { cwd, stdio: 'inherit' })
  if (result.error) throw result.error
  if (result.status !== 0) throw new Error(`${command} ${args.join(' ')} did not complete successfully.`)
}

function start(command, args, cwd) {
  const child = spawn(command, args, { cwd, stdio: 'inherit' })
  children.push(child)
  child.once('error', (error) => {
    console.error(error.message)
    stop(1)
  })
  child.once('exit', (code) => stop(code ?? 1))
}

const children = []
let stopping = false
function stop(code) {
  if (stopping) return
  stopping = true
  process.exitCode = code
  for (const child of children) {
    if (child.pid && child.exitCode === null && child.signalCode === null) child.kill()
  }
}

try {
  if (!existsSync(python)) {
    setup(windows ? 'py' : 'python3', windows ? ['-3.11', '-m', 'venv', venv] : ['-m', 'venv', venv], backend)
  }

  const pipCheck = spawnSync(python, ['-c', 'import fastapi, uvicorn'], { cwd: backend, stdio: 'ignore' })
  if (pipCheck.status !== 0) setup(python, ['-m', 'pip', 'install', '-r', 'requirements.txt'], backend)

  if (!existsSync(vite)) {
    if (windows) setup('cmd.exe', ['/d', '/c', 'npm ci'], frontend)
    else setup('npm', ['ci'], frontend)
  }

  for (const signal of ['SIGINT', 'SIGTERM']) process.once(signal, () => stop(0))
  start(python, ['-m', 'uvicorn', 'app.main:app', '--port', '8000'], backend)
  start(process.execPath, [vite, '--port', '5173', '--strictPort'], frontend)
} catch (error) {
  console.error(error.message)
  stop(1)
}
