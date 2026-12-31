const { spawn } = require('child_process');

// Try to use a pseudo-terminal approach or at least unbuffer output?
// No, windows doesn't have unbuffer.
// We can try to force Node to be in TTY mode?
// process.stdout.isTTY = true? No, child process.

const child = spawn('claude', ['--dangerously-skip-permissions', 'Hello'], {
    shell: true,
    stdio: ['pipe', 'pipe', 'pipe'],
    env: { ...process.env, CI: 'true', TERM: 'xterm-256color' } // Trick it?
});

child.stdout.on('data', d => console.log(`STDOUT: ${d}`));
child.stderr.on('data', d => console.log(`STDERR: ${d}`));
child.on('close', c => console.log(`EXIT: ${c}`));

setTimeout(() => child.kill(), 10000);
