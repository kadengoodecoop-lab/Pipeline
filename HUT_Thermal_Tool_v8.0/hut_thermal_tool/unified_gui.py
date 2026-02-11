"""
HUT Thermal Analysis Suite v8.0 - Beautiful Modern Interface
Slate blue-gray with vibrant orange accents - Professional & Stunning
"""
import sys
import json
import threading
import queue
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox


class UnifiedThermalGUI:
    """Beautiful modern GUI with professional design"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("HUT Thermal Analysis Suite v8.0")
        self.root.geometry("1200x850")
        self.root.resizable(True, True)
        
        # Configuration
        self.config_file = Path.home() / '.hut_thermal_config.json'
        
        # State
        self.processing = False
        self.process_thread = None
        self.log_queue = queue.Queue()
        
        # Setup styles first
        self.setup_styles()
        
        # Load config
        self.load_config()
        
        # Build UI
        self.create_widgets()
        
        # Start log monitor
        self.check_log_queue()
        
        # Center window
        self.center_window()
    
    def setup_styles(self):
        """Beautiful modern design - Slate blues with vibrant orange"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # BEAUTIFUL Color Palette - Modern slate with vibrant orange
        self.colors = {
            'bg': '#f8fafc',              # Soft off-white (slate-50)
            'bg_card': '#ffffff',         # Pure white cards
            'bg_input': '#f1f5f9',        # Light slate (slate-100)
            'bg_hover': '#e2e8f0',        # Hover state (slate-200)
            'bg_section': '#f8fafc',      # Section background
            'slate': '#64748b',           # Medium slate (slate-500)
            'slate_dark': '#475569',      # Dark slate (slate-600)
            'slate_light': '#94a3b8',     # Light slate (slate-400)
            'orange': '#ff6b35',          # Vibrant engineering orange
            'orange_hover': '#ff8555',    # Lighter orange
            'orange_dark': '#e65a2e',     # Darker orange
            'orange_glow': '#fff4f0',     # Soft orange glow
            'text': '#1e293b',            # Almost black (slate-800)
            'text_secondary': '#64748b',  # Medium slate (slate-500)
            'text_dim': '#94a3b8',        # Light slate (slate-400)
            'border': '#e2e8f0',          # Border slate (slate-200)
            'border_strong': '#cbd5e1',   # Stronger border (slate-300)
            'border_focus': '#ff6b35',    # Orange focus
            'success': '#10b981',         # Emerald green
            'warning': '#f59e0b',         # Amber
            'danger': '#ef4444',          # Red
            'info': '#3b82f6',            # Blue
        }
        
        self.root.configure(bg=self.colors['bg'])
        
        # Title styles
        style.configure('Title.TLabel',
                       background=self.colors['bg'],
                       foreground=self.colors['orange'],
                       font=('Segoe UI', 22, 'bold'))
        
        style.configure('Subtitle.TLabel',
                       background=self.colors['bg'],
                       foreground=self.colors['slate'],
                       font=('Segoe UI', 10))
        
        # Primary button - Vibrant orange with shadow effect
        style.configure('Primary.TButton',
                       background=self.colors['orange'],
                       foreground='white',
                       font=('Segoe UI Semibold', 10),
                       borderwidth=0,
                       relief='flat',
                       padding=(28, 14))
        
        style.map('Primary.TButton',
                 background=[('active', self.colors['orange_hover']),
                           ('pressed', self.colors['orange_dark']),
                           ('disabled', self.colors['border_strong'])],
                 foreground=[('disabled', self.colors['text_dim'])])
        
        # Secondary button - Slate with subtle style
        style.configure('Secondary.TButton',
                       background=self.colors['bg_input'],
                       foreground=self.colors['slate_dark'],
                       font=('Segoe UI', 9),
                       borderwidth=1,
                       relief='flat',
                       padding=(18, 11))
        
        style.map('Secondary.TButton',
                 background=[('active', self.colors['bg_hover']),
                           ('disabled', self.colors['bg_input'])],
                 foreground=[('disabled', self.colors['text_dim'])],
                 bordercolor=[('!disabled', self.colors['border_strong'])])
        
        # Danger button
        style.configure('Danger.TButton',
                       background=self.colors['danger'],
                       foreground='white',
                       font=('Segoe UI', 9),
                       borderwidth=0,
                       relief='flat',
                       padding=(18, 11))
        
        style.map('Danger.TButton',
                 background=[('active', '#dc2626')])
        
        # Labels
        style.configure('TLabel',
                       background=self.colors['bg'],
                       foreground=self.colors['text'],
                       font=('Segoe UI', 9))
        
        style.configure('Header.TLabel',
                       background=self.colors['bg_card'],
                       foreground=self.colors['orange'],
                       font=('Segoe UI Semibold', 11))
        
        style.configure('SectionLabel.TLabel',
                       background=self.colors['bg_card'],
                       foreground=self.colors['slate_dark'],
                       font=('Segoe UI Semibold', 10))
        
        # Frames
        style.configure('TFrame',
                       background=self.colors['bg'])
        
        style.configure('Card.TFrame',
                       background=self.colors['bg_card'],
                       relief='flat',
                       borderwidth=0)
        
        # Notebook (tabs) - Beautiful modern tabs
        style.configure('TNotebook',
                       background=self.colors['bg'],
                       borderwidth=0,
                       tabmargins=[0, 8, 0, 0])
        
        style.configure('TNotebook.Tab',
                       background=self.colors['bg_input'],
                       foreground=self.colors['slate'],
                       padding=[24, 12],
                       borderwidth=0,
                       font=('Segoe UI Semibold', 10))
        
        style.map('TNotebook.Tab',
                 background=[('selected', self.colors['orange']),
                           ('active', self.colors['orange_hover'])],
                 foreground=[('selected', 'white'),
                           ('active', 'white')],
                 expand=[('selected', [0, 0, 0, 0])])
        
        # Entry fields - Clean modern inputs
        style.configure('TEntry',
                       fieldbackground=self.colors['bg_input'],
                       foreground=self.colors['text'],
                       bordercolor=self.colors['border_strong'],
                       lightcolor=self.colors['border'],
                       darkcolor=self.colors['border'],
                       insertcolor=self.colors['orange'],
                       borderwidth=1,
                       relief='flat')
        
        style.map('TEntry',
                 fieldbackground=[('focus', 'white')],
                 bordercolor=[('focus', self.colors['border_focus']),
                            ('!focus', self.colors['border_strong'])])
        
        # Checkbutton
        style.configure('TCheckbutton',
                       background=self.colors['bg_card'],
                       foreground=self.colors['text'],
                       font=('Segoe UI', 9))
        
        style.map('TCheckbutton',
                 background=[('active', self.colors['bg_card'])],
                 foreground=[('disabled', self.colors['text_dim'])])
        
        # Spinbox
        style.configure('TSpinbox',
                       fieldbackground=self.colors['bg_input'],
                       foreground=self.colors['text'],
                       bordercolor=self.colors['border_strong'],
                       arrowcolor=self.colors['slate'],
                       borderwidth=1,
                       relief='flat')
        
        style.map('TSpinbox',
                 fieldbackground=[('focus', 'white')],
                 bordercolor=[('focus', self.colors['border_focus'])])
        
        # Progressbar - Orange with style
        style.configure('TProgressbar',
                       background=self.colors['orange'],
                       troughcolor=self.colors['bg_input'],
                       borderwidth=0,
                       thickness=10)
        
        # LabelFrame - Clean sectioned look
        style.configure('TLabelframe',
                       background=self.colors['bg_card'],
                       foreground=self.colors['slate_dark'],
                       bordercolor=self.colors['border'],
                       borderwidth=1,
                       relief='flat')
        
        style.configure('TLabelframe.Label',
                       background=self.colors['bg_card'],
                       foreground=self.colors['orange'],
                       font=('Segoe UI Semibold', 10))
    
    def create_widgets(self):
        """Build the beautiful interface"""
        # Main container with padding
        main_container = ttk.Frame(self.root, style='TFrame')
        main_container.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # Header with subtle styling
        header = ttk.Frame(main_container, style='TFrame')
        header.pack(fill=tk.X, padx=30, pady=(25, 15))
        
        ttk.Label(header,
                 text="HUT Thermal Analysis Suite",
                 style='Title.TLabel').pack(anchor=tk.W)
        
        ttk.Label(header,
                 text="Version 8.0 • Professional Thermal Data Analysis",
                 style='Subtitle.TLabel').pack(anchor=tk.W, pady=(5, 0))
        
        # Add subtle separator
        sep = tk.Frame(main_container, bg=self.colors['border'], height=1)
        sep.pack(fill=tk.X, padx=30, pady=(0, 20))
        
        # Tabbed interface with modern styling
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 20))
        
        # Create tabs
        self.create_pipeline_tab()
        self.create_aggregate_tab()
    
    def create_pipeline_tab(self):
        """Beautiful pipeline processing tab"""
        # Main tab with card background
        tab = ttk.Frame(self.notebook, style='Card.TFrame')
        self.notebook.add(tab, text="📊  Processing Pipeline")
        
        # Scrollable container
        canvas = tk.Canvas(tab, bg=self.colors['bg_card'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, style='Card.TFrame')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=1140)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Enable mousewheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Content container
        content = ttk.Frame(scrollable_frame, style='Card.TFrame', padding=25)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Folder selection - Beautiful card style
        folders_frame = ttk.LabelFrame(content, text="📁 Folder Configuration", padding=20)
        folders_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.folder_entries = {}
        folders = [
            ('input', 'Input Folder', 'Raw thermal data location'),
            ('output', 'Output Folder', 'Processed CSV files'),
            ('plots', 'Plots Folder', 'Session visualization plots'),
            ('minmax', 'MinMax Folder', 'Summary analysis & reports')
        ]
        
        for i, (key, label, tooltip) in enumerate(folders):
            row = ttk.Frame(folders_frame, style='Card.TFrame')
            row.pack(fill=tk.X, pady=5)
            
            # Label with fixed width
            lbl = ttk.Label(row, text=f"{label}:", width=14, 
                           foreground=self.colors['slate_dark'],
                           font=('Segoe UI', 9))
            lbl.pack(side=tk.LEFT, padx=(0, 10))
            
            # Entry field
            entry = ttk.Entry(row)
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
            self.folder_entries[key] = entry
            
            # Browse button
            ttk.Button(row, text="Browse",
                      command=lambda k=key: self.browse_folder(k),
                      style='Secondary.TButton',
                      width=12).pack(side=tk.LEFT)
        
        # Options section
        options_frame = ttk.LabelFrame(content, text="⚙️ Processing Options", padding=20)
        options_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Mode selection with visual separation
        mode_section = ttk.Frame(options_frame, style='Card.TFrame')
        mode_section.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(mode_section, text="Processing Mode",
                 style='SectionLabel.TLabel').pack(anchor=tk.W, pady=(0, 8))
        
        mode_options = ttk.Frame(mode_section, style='Card.TFrame')
        mode_options.pack(fill=tk.X)
        
        self.extract_var = tk.BooleanVar(value=False)
        self.skip_rename_var = tk.BooleanVar(value=False)
        
        ttk.Checkbutton(mode_options, text="Extract ZIP files first",
                       variable=self.extract_var,
                       command=self.on_mode_change).pack(side=tk.LEFT, padx=(0, 25))
        
        ttk.Checkbutton(mode_options, text="Reprocess existing data (skip extraction & rename)",
                       variable=self.skip_rename_var,
                       command=self.on_mode_change).pack(side=tk.LEFT)
        
        # Separator
        tk.Frame(options_frame, bg=self.colors['border'], height=1).pack(fill=tk.X, pady=15)
        
        # Processing settings in grid
        settings_section = ttk.Frame(options_frame, style='Card.TFrame')
        settings_section.pack(fill=tk.X)
        
        ttk.Label(settings_section, text="Processing Settings",
                 style='SectionLabel.TLabel').pack(anchor=tk.W, pady=(0, 8))
        
        # Two-column layout
        cols_frame = ttk.Frame(settings_section, style='Card.TFrame')
        cols_frame.pack(fill=tk.X)
        
        # Left column
        left_col = ttk.Frame(cols_frame, style='Card.TFrame')
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 20))
        
        self.plot_var = tk.BooleanVar(value=True)
        self.reuse_var = tk.BooleanVar(value=True)
        self.lenient_var = tk.BooleanVar(value=True)
        
        ttk.Checkbutton(left_col, text="Generate visualization plots",
                       variable=self.plot_var).pack(anchor=tk.W, pady=3)
        ttk.Checkbutton(left_col, text="Reuse existing ROIs (faster)",
                       variable=self.reuse_var).pack(anchor=tk.W, pady=3)
        ttk.Checkbutton(left_col, text="Lenient marker detection",
                       variable=self.lenient_var).pack(anchor=tk.W, pady=3)
        
        # Right column - Numeric settings
        right_col = ttk.Frame(cols_frame, style='Card.TFrame')
        right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Frame rate
        fr_row = ttk.Frame(right_col, style='Card.TFrame')
        fr_row.pack(anchor=tk.W, pady=3, fill=tk.X)
        ttk.Label(fr_row, text="Frame rate:", width=15).pack(side=tk.LEFT)
        self.framerate_var = tk.DoubleVar(value=15.0)
        ttk.Spinbox(fr_row, from_=1, to=60, textvariable=self.framerate_var,
                   width=10).pack(side=tk.LEFT, padx=8)
        ttk.Label(fr_row, text="fps", foreground=self.colors['text_dim']).pack(side=tk.LEFT)
        
        # Jobs
        jobs_row = ttk.Frame(right_col, style='Card.TFrame')
        jobs_row.pack(anchor=tk.W, pady=3, fill=tk.X)
        ttk.Label(jobs_row, text="Parallel jobs:", width=15).pack(side=tk.LEFT)
        self.jobs_var = tk.IntVar(value=4)
        ttk.Spinbox(jobs_row, from_=1, to=16, textvariable=self.jobs_var,
                   width=10).pack(side=tk.LEFT, padx=8)
        ttk.Label(jobs_row, text="workers", foreground=self.colors['text_dim']).pack(side=tk.LEFT)
        
        # Outlier detection
        outlier_row = ttk.Frame(right_col, style='Card.TFrame')
        outlier_row.pack(anchor=tk.W, pady=3, fill=tk.X)
        
        self.outlier_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(outlier_row, text="Outlier detection:",
                       variable=self.outlier_var, width=15).pack(side=tk.LEFT)
        
        self.outlier_threshold_var = tk.DoubleVar(value=0.39)
        ttk.Spinbox(outlier_row, from_=0.0, to=1.0, increment=0.01,
                   textvariable=self.outlier_threshold_var,
                   width=10).pack(side=tk.LEFT, padx=8)
        ttk.Label(outlier_row, text="threshold", foreground=self.colors['text_dim']).pack(side=tk.LEFT)
        
        # Controls section with beautiful styling
        control_frame = ttk.Frame(content, style='Card.TFrame')
        control_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Buttons
        btn_container = ttk.Frame(control_frame, style='Card.TFrame')
        btn_container.pack(fill=tk.X)
        
        self.start_btn = ttk.Button(btn_container,
                                    text="▶  Start Processing",
                                    command=self.start_processing,
                                    style='Primary.TButton')
        self.start_btn.pack(side=tk.LEFT, padx=(0, 12))
        
        self.stop_btn = ttk.Button(btn_container,
                                   text="■  Stop",
                                   command=self.stop_processing,
                                   style='Danger.TButton',
                                   state='disabled')
        self.stop_btn.pack(side=tk.LEFT)
        
        # Status on right side
        status_container = ttk.Frame(btn_container, style='Card.TFrame')
        status_container.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(30, 0))
        
        self.status_label = ttk.Label(status_container,
                                      text="Ready to process",
                                      font=('Segoe UI Semibold', 10),
                                      foreground=self.colors['slate'])
        self.status_label.pack(side=tk.LEFT, padx=(0, 12))
        
        self.progress_bar = ttk.Progressbar(status_container, mode='indeterminate')
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Log section - Beautiful console-style
        log_frame = ttk.LabelFrame(content, text="📋 Processing Log", padding=15)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        # Log text widget with modern styling
        self.log_text = scrolledtext.ScrolledText(log_frame,
                                                  height=14,
                                                  bg='#0f172a',  # Dark slate for console feel
                                                  fg='#e2e8f0',  # Light text
                                                  font=('Consolas', 9),
                                                  wrap=tk.WORD,
                                                  relief=tk.FLAT,
                                                  borderwidth=0,
                                                  insertbackground=self.colors['orange'])
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Log tags with beautiful colors
        self.log_text.tag_config('info', foreground='#cbd5e1')
        self.log_text.tag_config('success', foreground='#34d399')
        self.log_text.tag_config('warning', foreground='#fbbf24')
        self.log_text.tag_config('error', foreground='#f87171')
        self.log_text.tag_config('stage', foreground='#ff6b35', font=('Consolas', 9, 'bold'))
        
        # Clear button
        ttk.Button(log_frame, text="Clear Log",
                  command=self.clear_log,
                  style='Secondary.TButton').pack()
    
    def create_aggregate_tab(self):
        """Beautiful aggregate trends tab"""
        tab = ttk.Frame(self.notebook, style='Card.TFrame')
        self.notebook.add(tab, text="📈  Aggregate Trends")
        
        # Content with padding
        content = ttk.Frame(tab, style='Card.TFrame', padding=25)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Source folder section
        source_frame = ttk.LabelFrame(content, text="📂 Data Source", padding=20)
        source_frame.pack(fill=tk.X, pady=(0, 20))
        
        input_row = ttk.Frame(source_frame, style='Card.TFrame')
        input_row.pack(fill=tk.X)
        
        ttk.Label(input_row, text="Root Folder:", width=14,
                 foreground=self.colors['slate_dark']).pack(side=tk.LEFT, padx=(0, 10))
        
        self.agg_root_entry = ttk.Entry(input_row)
        self.agg_root_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(input_row, text="Browse",
                  command=self.browse_agg_root,
                  style='Secondary.TButton',
                  width=12).pack(side=tk.LEFT, padx=(0, 8))
        
        ttk.Button(input_row, text="Scan Folders",
                  command=self.scan_folders,
                  style='Primary.TButton',
                  width=14).pack(side=tk.LEFT)
        
        # Folder selection section
        select_frame = ttk.LabelFrame(content, text="📋 Select Sessions to Aggregate", padding=20)
        select_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # Selection buttons
        btn_row = ttk.Frame(select_frame, style='Card.TFrame')
        btn_row.pack(fill=tk.X, pady=(0, 12))
        
        ttk.Button(btn_row, text="☑ Select All",
                  command=self.select_all_folders,
                  style='Secondary.TButton').pack(side=tk.LEFT, padx=(0, 8))
        
        ttk.Button(btn_row, text="☐ Clear Selection",
                  command=self.clear_all_folders,
                  style='Secondary.TButton').pack(side=tk.LEFT)
        
        # Listbox with modern styling
        list_container = tk.Frame(select_frame, bg=self.colors['border_strong'], 
                                 bd=1, relief=tk.FLAT)
        list_container.pack(fill=tk.BOTH, expand=True)
        
        list_inner = tk.Frame(list_container, bg=self.colors['bg_input'])
        list_inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        
        scrollbar = tk.Scrollbar(list_inner, bg=self.colors['bg_input'])
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=2, pady=2)
        
        self.folder_listbox = tk.Listbox(list_inner,
                                         selectmode=tk.MULTIPLE,
                                         yscrollcommand=scrollbar.set,
                                         bg=self.colors['bg_input'],
                                         fg=self.colors['text'],
                                         font=('Segoe UI', 9),
                                         selectbackground=self.colors['orange'],
                                         selectforeground='white',
                                         relief=tk.FLAT,
                                         borderwidth=0,
                                         highlightthickness=0,
                                         activestyle='none')
        self.folder_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=8)
        scrollbar.config(command=self.folder_listbox.yview)
        
        # Output folder section
        output_frame = ttk.LabelFrame(content, text="💾 Output Destination", padding=20)
        output_frame.pack(fill=tk.X, pady=(0, 20))
        
        output_row = ttk.Frame(output_frame, style='Card.TFrame')
        output_row.pack(fill=tk.X)
        
        ttk.Label(output_row, text="Output Folder:", width=14,
                 foreground=self.colors['slate_dark']).pack(side=tk.LEFT, padx=(0, 10))
        
        self.agg_output_entry = ttk.Entry(output_row)
        self.agg_output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(output_row, text="Browse",
                  command=self.browse_agg_output,
                  style='Secondary.TButton',
                  width=12).pack(side=tk.LEFT)
        
        # Controls
        agg_control = ttk.Frame(content, style='Card.TFrame')
        agg_control.pack(fill=tk.X)
        
        self.agg_start_btn = ttk.Button(agg_control,
                                        text="▶  Start Aggregation",
                                        command=self.start_aggregation,
                                        style='Primary.TButton')
        self.agg_start_btn.pack(side=tk.LEFT, padx=(0, 12))
        
        self.agg_stop_btn = ttk.Button(agg_control,
                                       text="■  Stop",
                                       command=self.stop_aggregation,
                                       style='Danger.TButton',
                                       state='disabled')
        self.agg_stop_btn.pack(side=tk.LEFT)
        
        # Status
        agg_status_container = ttk.Frame(agg_control, style='Card.TFrame')
        agg_status_container.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(30, 0))
        
        self.agg_status_label = ttk.Label(agg_status_container,
                                          text="Ready to aggregate",
                                          font=('Segoe UI Semibold', 10),
                                          foreground=self.colors['slate'])
        self.agg_status_label.pack(side=tk.LEFT)
    
    def on_mode_change(self):
        """Handle mutual exclusivity"""
        if self.skip_rename_var.get():
            self.extract_var.set(False)
        elif self.extract_var.get():
            self.skip_rename_var.set(False)
    
    def browse_folder(self, key):
        """Browse for folder"""
        folder = filedialog.askdirectory(title=f"Select {key.title()} Folder")
        if folder:
            self.folder_entries[key].delete(0, tk.END)
            self.folder_entries[key].insert(0, folder)
            self.save_config()  # Auto-save when folder selected
    
    def browse_agg_root(self):
        """Browse for aggregate root"""
        folder = filedialog.askdirectory(title="Select Data Root Folder")
        if folder:
            self.agg_root_entry.delete(0, tk.END)
            self.agg_root_entry.insert(0, folder)
            self.save_config()  # Auto-save when folder selected
            self.scan_folders()
    
    def browse_agg_output(self):
        """Browse for aggregate output"""
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.agg_output_entry.delete(0, tk.END)
            self.agg_output_entry.insert(0, folder)
            self.save_config()  # Auto-save when folder selected
    
    def scan_folders(self):
        """Scan for folders with Excel files"""
        root_path = self.agg_root_entry.get().strip()
        if not root_path:
            messagebox.showwarning("No Folder", "Please select a root folder first")
            return
        
        root = Path(root_path)
        if not root.exists():
            messagebox.showerror("Invalid", "Folder does not exist")
            return
        
        self.folder_listbox.delete(0, tk.END)
        
        folders = []
        for item in sorted(root.iterdir()):
            if item.is_dir():
                excel_files = list(item.glob("*_min_max.xlsx"))
                if excel_files:
                    display = f"{item.name}  •  {len(excel_files)} file{'s' if len(excel_files) > 1 else ''}"
                    folders.append(display)
        
        if not folders:
            messagebox.showwarning("No Data", "No folders with *_min_max.xlsx files found")
            return
        
        for folder in folders:
            self.folder_listbox.insert(tk.END, folder)
        
        self.folder_listbox.selection_set(0, tk.END)
        self.agg_status_label.config(
            text=f"Found {len(folders)} session{'s' if len(folders) > 1 else ''}",
            foreground=self.colors['success']
        )
    
    def select_all_folders(self):
        """Select all"""
        self.folder_listbox.selection_set(0, tk.END)
    
    def clear_all_folders(self):
        """Clear selection"""
        self.folder_listbox.selection_clear(0, tk.END)
    
    def validate_inputs(self):
        """Validate inputs"""
        for key, entry in self.folder_entries.items():
            if not entry.get().strip():
                messagebox.showerror("Missing Input", f"Please select {key} folder")
                return False
        return True
    
    def start_processing(self):
        """Start processing"""
        if not self.validate_inputs():
            return
        
        if self.processing:
            messagebox.showwarning("Already Running", "Processing is already in progress")
            return
        
        self.save_config()
        
        self.processing = True
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.progress_bar.start(10)
        self.status_label.config(text="Processing...", foreground=self.colors['orange'])
        
        self.clear_log()
        self.log("="*70, 'stage')
        self.log("HUT THERMAL PIPELINE v8.0 - STARTED", 'stage')
        self.log("="*70, 'stage')
        
        self.process_thread = threading.Thread(target=self.run_pipeline, daemon=True)
        self.process_thread.start()
    
    def stop_processing(self):
        """Stop processing"""
        if messagebox.askyesno("Stop Processing", "Are you sure you want to stop?"):
            self.log("Stop requested by user", 'warning')
            self.processing = False
    
    def run_pipeline(self):
        """Execute pipeline"""
        try:
            from .thermal_pipeline import run_pipeline
            import contextlib
            
            class LogWriter:
                def __init__(self, log_func):
                    self.log_func = log_func
                def write(self, message):
                    if message.strip():
                        msg_lower = message.lower()
                        if '✓' in message or 'complete' in msg_lower:
                            level = 'success'
                        elif 'error' in msg_lower or 'failed' in msg_lower:
                            level = 'error'
                        elif 'warning' in msg_lower:
                            level = 'warning'
                        elif '=====' in message or '[stage' in msg_lower:
                            level = 'stage'
                        else:
                            level = 'info'
                        self.log_func(message.strip(), level)
                def flush(self):
                    pass
            
            log_writer = LogWriter(self.log)
            
            with contextlib.redirect_stdout(log_writer), contextlib.redirect_stderr(log_writer):
                run_pipeline(
                    download_dir=Path(self.folder_entries['input'].get()),
                    output_dir=Path(self.folder_entries['output'].get()),
                    plots_dir=Path(self.folder_entries['plots'].get()),
                    minmax_dir=Path(self.folder_entries['minmax'].get()),
                    extract_zips=self.extract_var.get(),
                    skip_rename=self.skip_rename_var.get(),
                    frame_rate=self.framerate_var.get(),
                    plot_contrast=self.plot_var.get(),
                    jobs=self.jobs_var.get(),
                    reuse_rois=self.reuse_var.get(),
                    lenient_markers=self.lenient_var.get(),
                    detect_outliers=self.outlier_var.get(),
                    outlier_threshold=self.outlier_threshold_var.get(),
                    verbose=True
                )
            
            self.log("="*70, 'stage')
            self.log("✓ PIPELINE COMPLETED SUCCESSFULLY!", 'success')
            self.log("="*70, 'stage')
            
            self.root.after(0, lambda: self.status_label.config(
                text="✓ Complete!", foreground=self.colors['success']))
            
            self.root.after(0, lambda: messagebox.showinfo(
                "Complete", "Pipeline completed successfully!"))
            
        except Exception as e:
            import traceback
            self.log("="*70, 'error')
            self.log(f"✗ ERROR: {str(e)}", 'error')
            self.log("="*70, 'error')
            
            for line in traceback.format_exc().split('\n'):
                if line.strip():
                    self.log(line, 'error')
            
            self.root.after(0, lambda: self.status_label.config(
                text="✗ Failed", foreground=self.colors['danger']))
            self.root.after(0, lambda: messagebox.showerror("Error", f"Pipeline failed:\n\n{str(e)}"))
        
        finally:
            self.processing = False
            self.root.after(0, lambda: self.start_btn.config(state='normal'))
            self.root.after(0, lambda: self.stop_btn.config(state='disabled'))
            self.root.after(0, lambda: self.progress_bar.stop())
    
    def start_aggregation(self):
        """Start aggregation"""
        root_path = self.agg_root_entry.get().strip()
        output_path = self.agg_output_entry.get().strip()
        
        if not root_path or not output_path:
            messagebox.showerror("Missing Info", "Please select root and output folders")
            return
        
        selected_indices = self.folder_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("No Selection", "Please select at least one folder")
            return
        
        selected_folders = []
        for idx in selected_indices:
            display_text = self.folder_listbox.get(idx)
            folder_name = display_text.split('  •  ')[0]
            selected_folders.append(folder_name)
        
        self.processing = True
        self.agg_start_btn.config(state='disabled')
        self.agg_stop_btn.config(state='normal')
        self.agg_status_label.config(text="Processing...", foreground=self.colors['orange'])
        
        thread = threading.Thread(
            target=self.run_aggregation,
            args=(root_path, selected_folders, output_path),
            daemon=True
        )
        thread.start()
    
    def stop_aggregation(self):
        """Stop aggregation"""
        self.processing = False
    
    def run_aggregation(self, root_path, selected_folders, output_path):
        """Execute aggregation"""
        try:
            from .aggregate_trends import aggregate_selected_folders
            import contextlib
            
            class LogCapture:
                def __init__(self, log_func):
                    self.log_func = log_func
                def write(self, msg):
                    if msg.strip():
                        if '✓' in msg or 'success' in msg.lower():
                            level = 'success'
                        elif '✗' in msg or 'error' in msg.lower():
                            level = 'error'
                        else:
                            level = 'info'
                        self.log_func(msg.strip(), level)
                def flush(self):
                    pass
            
            log_capture = LogCapture(self.log)
            
            with contextlib.redirect_stdout(log_capture), contextlib.redirect_stderr(log_capture):
                result = aggregate_selected_folders(
                    data_root=Path(root_path),
                    selected_folders=selected_folders,
                    output_dir=Path(output_path),
                    verbose=True
                )
            
            if result:
                self.root.after(0, lambda: self.agg_status_label.config(
                    text="✓ Complete", foreground=self.colors['success']))
                self.root.after(0, lambda: messagebox.showinfo(
                    "Success", f"Aggregation complete!\n\nResults: {output_path}"))
            else:
                self.root.after(0, lambda: self.agg_status_label.config(
                    text="✗ No data found", foreground=self.colors['danger']))
        
        except Exception as e:
            self.root.after(0, lambda: self.agg_status_label.config(
                text="✗ Error", foreground=self.colors['danger']))
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        
        finally:
            self.processing = False
            self.root.after(0, lambda: self.agg_start_btn.config(state='normal'))
            self.root.after(0, lambda: self.agg_stop_btn.config(state='disabled'))
    
    def log(self, message, level='info'):
        """Add to log"""
        self.log_queue.put((message, level))
    
    def check_log_queue(self):
        """Check log queue"""
        try:
            while True:
                message, level = self.log_queue.get_nowait()
                timestamp = datetime.now().strftime('%H:%M:%S')
                self.log_text.insert(tk.END, f"[{timestamp}] {message}\n", level)
                self.log_text.see(tk.END)
        except queue.Empty:
            pass
        self.root.after(100, self.check_log_queue)
    
    def clear_log(self):
        """Clear log"""
        self.log_text.delete('1.0', tk.END)
    
    def load_config(self):
        """Load saved configuration"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    return config
        except:
            pass
        return {}
    
    def save_config(self):
        """Save complete configuration"""
        try:
            config = {
                # Folder paths
                'input': self.folder_entries['input'].get(),
                'output': self.folder_entries['output'].get(),
                'plots': self.folder_entries['plots'].get(),
                'minmax': self.folder_entries['minmax'].get(),
                
                # Processing mode
                'extract_zips': self.extract_var.get(),
                'skip_rename': self.skip_rename_var.get(),
                
                # Processing options
                'generate_plots': self.plot_var.get(),
                'reuse_rois': self.reuse_var.get(),
                'lenient_markers': self.lenient_var.get(),
                
                # Numeric settings
                'frame_rate': self.framerate_var.get(),
                'parallel_jobs': self.jobs_var.get(),
                
                # Outlier detection
                'detect_outliers': self.outlier_var.get(),
                'outlier_threshold': self.outlier_threshold_var.get(),
                
                # Aggregate settings
                'agg_root_folder': self.agg_root_entry.get(),
                'agg_output_folder': self.agg_output_entry.get(),
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def center_window(self):
        """Center window"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def on_closing(self):
        """Handle close"""
        if self.processing:
            if messagebox.askokcancel("Quit", "Processing is running. Quit anyway?"):
                self.save_config()
                self.root.destroy()
        else:
            self.save_config()
            self.root.destroy()


def main():
    """Launch the beautiful GUI"""
    root = tk.Tk()
    app = UnifiedThermalGUI(root)
    
    # Load and restore saved configuration
    config = app.load_config()
    
    # Restore folder paths
    for key in ['input', 'output', 'plots', 'minmax']:
        if key in config and config[key]:
            app.folder_entries[key].delete(0, tk.END)
            app.folder_entries[key].insert(0, config[key])
    
    # Restore processing mode
    if 'extract_zips' in config:
        app.extract_var.set(config['extract_zips'])
    if 'skip_rename' in config:
        app.skip_rename_var.set(config['skip_rename'])
    
    # Restore processing options
    if 'generate_plots' in config:
        app.plot_var.set(config['generate_plots'])
    if 'reuse_rois' in config:
        app.reuse_var.set(config['reuse_rois'])
    if 'lenient_markers' in config:
        app.lenient_var.set(config['lenient_markers'])
    
    # Restore numeric settings
    if 'frame_rate' in config:
        app.framerate_var.set(config['frame_rate'])
    if 'parallel_jobs' in config:
        app.jobs_var.set(config['parallel_jobs'])
    
    # Restore outlier detection
    if 'detect_outliers' in config:
        app.outlier_var.set(config['detect_outliers'])
    if 'outlier_threshold' in config:
        app.outlier_threshold_var.set(config['outlier_threshold'])
    
    # Restore aggregate settings
    if 'agg_root_folder' in config and config['agg_root_folder']:
        app.agg_root_entry.delete(0, tk.END)
        app.agg_root_entry.insert(0, config['agg_root_folder'])
    if 'agg_output_folder' in config and config['agg_output_folder']:
        app.agg_output_entry.delete(0, tk.END)
        app.agg_output_entry.insert(0, config['agg_output_folder'])
    
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == '__main__':
    main()
