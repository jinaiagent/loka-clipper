// Prevents additional console window on Windows in release
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::sync::Mutex;
use tauri::{Manager, State};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Clone)]
struct Clip {
    id: String,
    path: String,
    start: f64,
    end: f64,
    duration: f64,
    score: f64,
    text: String,
}

#[derive(Serialize, Deserialize)]
struct ProcessResult {
    clips: Vec<Clip>,
    total_clips: usize,
}

#[derive(Serialize, Clone)]
struct ProgressPayload {
    stage: String,
    percent: f64,
}

struct AppState {
    work_dir: PathBuf,
    output_dir: PathBuf,
}

#[tauri::command]
async fn process_video(
    url: String,
    vertical: bool,
    burn_subs: bool,
    state: State<'_, Mutex<AppState>>,
    app_handle: tauri::AppHandle,
) -> Result<ProcessResult, String> {
    let state = state.lock().unwrap();
    let work_dir = state.work_dir.clone();
    let output_dir = state.output_dir.clone();
    drop(state);

    // Build Python command
    let engine_path = app_handle
        .path_resolver()
        .resolve_resource("engine/pipeline.py")
        .ok_or("Failed to resolve engine path")?;

    let python_exe = if cfg!(windows) {
        "python.exe"
    } else {
        "python3"
    };

    let mut cmd = Command::new(python_exe);
    cmd.arg(engine_path)
        .arg("--url")
        .arg(&url)
        .arg("--work-dir")
        .arg(&work_dir)
        .arg("--output-dir")
        .arg(&output_dir)
        .arg("--device")
        .arg("cuda")
        .arg("--model-size")
        .arg("large-v3");

    if vertical {
        cmd.arg("--vertical");
    }
    if burn_subs {
        cmd.arg("--burn-subs");
    }

    cmd.stdout(Stdio::piped()).stderr(Stdio::piped());

    let mut child = cmd.spawn().map_err(|e| format!("Failed to spawn: {}", e))?;

    // Read stdout line by line for progress
    use std::io::{BufRead, BufReader};
    if let Some(stdout) = child.stdout.take() {
        let reader = BufReader::new(stdout);
        for line in reader.lines() {
            if let Ok(line) = line {
                // Parse progress lines: [stage] percent%
                if line.starts_with('[') {
                    if let Some(stage_end) = line.find(']') {
                        let stage = line[1..stage_end].to_string();
                        let rest = &line[stage_end + 1..].trim();
                        if let Some(pct_str) = rest.strip_suffix('%') {
                            if let Ok(pct) = pct_str.trim().parse::<f64>() {
                                let _ = app_handle.emit_all(
                                    "progress",
                                    ProgressPayload {
                                        stage: stage.clone(),
                                        percent: pct / 100.0,
                                    },
                                );
                            }
                        }
                    }
                }
            }
        }
    }

    let output = child.wait_with_output().map_err(|e| format!("Process error: {}", e))?;

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!("Engine failed: {}", stderr));
    }

    // Parse manifest JSON
    let manifest_path = output_dir.join("manifest.json");
    let manifest_data = std::fs::read_to_string(&manifest_path)
        .map_err(|e| format!("Failed to read manifest: {}", e))?;

    let result: ProcessResult = serde_json::from_str(&manifest_data)
        .map_err(|e| format!("Failed to parse manifest: {}", e))?;

    Ok(result)
}

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            let app_dir = app
                .path_resolver()
                .app_data_dir()
                .unwrap_or_else(|| PathBuf::from("."));

            let work_dir = app_dir.join("work");
            let output_dir = app_dir.join("output");

            std::fs::create_dir_all(&work_dir).ok();
            std::fs::create_dir_all(&output_dir).ok();

            app.manage(Mutex::new(AppState {
                work_dir,
                output_dir,
            }));

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![process_video])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
