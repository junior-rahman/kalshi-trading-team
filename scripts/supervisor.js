const { spawn } = require('child_process');

const prompt = process.argv[2];
if (!prompt) {
    console.error("Please provide a prompt");
    process.exit(1);
}

// Spawn claude with specific flags to minimize interactivity but allow tools
const child = spawn('claude', ['--dangerously-skip-permissions', prompt], {
    shell: true, // Use shell to ensure command is found
    stdio: ['pipe', 'pipe', 'pipe']
});

let output = '';

child.stdout.on('data', (data) => {
    const str = data.toString();
    console.log(`[STDOUT] ${str}`);
    output += str;

    // Heuristic: If it asks for confirmation (which it shouldn't with dangerously-skip), verify.
    // But maybe it just prints output.
    // We need to wait for it to exit?
    // Interactive mode DOES NOT EXIT.
    // But we passed a prompt as an argument. 
    // Claue help says: `claude [options] [command] [prompt]`
    // If prompt is provided, does it run once?
    // Help says: "starts an interactive session by default"
    // If prompt provided, it likely starts session WITH that prompt.
    // And stays open.

    // We need to detect when it's "done" and kill it?
    // How do we know it's done?
    // It prints the prompt again? "> "
});

child.stderr.on('data', (data) => {
    console.error(`[STDERR] ${data}`);
});

child.on('close', (code) => {
    console.log(`[EXIT] Child process exited with code ${code}`);
});

// If it hangs, we might need to send "exit" or similar.
setTimeout(() => {
    console.log("Timeout - sending SIGTERM");
    child.kill();
}, 20000);
