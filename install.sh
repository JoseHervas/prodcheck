#!/bin/bash

# ProdCheck Installation Script
# Installs ProdCheck as a system-wide CLI tool

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
INSTALL_DIR="$HOME/.local/share/prodcheck"
BIN_DIR="$HOME/.local/bin"
VENV_DIR="$INSTALL_DIR/venv"

echo -e "${BLUE}🔍 ProdCheck CLI Installation Script${NC}"
echo "=================================================="

# Function to print status messages
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if Python 3 is available
check_python() {
    print_info "Checking Python installation..."
    
    if command -v python3 >/dev/null 2>&1; then
        PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
        print_status "Found Python $PYTHON_VERSION"
        
        # Check if version is >= 3.11
        PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
        PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)
        
        if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 11 ]; then
            print_status "Python version is compatible"
        else
            print_error "Python 3.11+ is required. Found: $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 not found. Please install Python 3.11 or later."
        exit 1
    fi
}

# Create directories
setup_directories() {
    print_info "Setting up installation directories..."
    
    mkdir -p "$INSTALL_DIR"
    mkdir -p "$BIN_DIR"
    
    print_status "Created installation directories"
}

# Create virtual environment
create_venv() {
    print_info "Creating virtual environment..."
    
    if [ -d "$VENV_DIR" ]; then
        print_warning "Virtual environment already exists. Removing..."
        rm -rf "$VENV_DIR"
    fi
    
    python3 -m venv "$VENV_DIR"
    print_status "Virtual environment created"
}

# Install package
install_package() {
    print_info "Installing ProdCheck package..."
    
    # Copy source code to install directory
    cp -r . "$INSTALL_DIR/source"
    
    # Activate venv and install
    source "$VENV_DIR/bin/activate"
    
    # Upgrade pip first
    pip install --upgrade pip >/dev/null 2>&1
    
    # Install the package in editable mode
    cd "$INSTALL_DIR/source"
    pip install -e . >/dev/null 2>&1
    
    deactivate
    
    print_status "Package installed successfully"
}

# Create wrapper script
create_wrapper() {
    print_info "Creating CLI wrapper script..."
    
    cat > "$BIN_DIR/prodcheck" << 'EOF'
#!/bin/bash

# ProdCheck CLI Wrapper Script
# Activates the virtual environment and runs the command

INSTALL_DIR="$HOME/.local/share/prodcheck"
VENV_DIR="$INSTALL_DIR/venv"
ENV_FILE="$INSTALL_DIR/.env"

# Check if installation exists
if [ ! -d "$VENV_DIR" ]; then
    echo "❌ ProdCheck installation not found. Please run install.sh"
    exit 1
fi

# Load environment variables if .env exists
if [ -f "$ENV_FILE" ]; then
    export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

# Activate virtual environment and run command
source "$VENV_DIR/bin/activate"
python -m prodcheck "$@"
deactivate
EOF

    chmod +x "$BIN_DIR/prodcheck"
    print_status "CLI wrapper created"
}

# Update PATH
update_path() {
    print_info "Configuring PATH..."
    
    # Check if BIN_DIR is already in PATH
    if [[ ":$PATH:" == *":$BIN_DIR:"* ]]; then
        print_status "PATH already configured"
        return
    fi
    
    # Determine shell configuration file
    SHELL_CONFIG=""
    if [ -n "$ZSH_VERSION" ] || [ "$SHELL" = "/bin/zsh" ] || [ "$SHELL" = "/usr/bin/zsh" ]; then
        SHELL_CONFIG="$HOME/.zshrc"
    elif [ -n "$BASH_VERSION" ] || [ "$SHELL" = "/bin/bash" ] || [ "$SHELL" = "/usr/bin/bash" ]; then
        if [ -f "$HOME/.bashrc" ]; then
            SHELL_CONFIG="$HOME/.bashrc"
        else
            SHELL_CONFIG="$HOME/.bash_profile"
        fi
    else
        print_warning "Unknown shell. Please manually add $BIN_DIR to your PATH"
        return
    fi
    
    # Add to shell config
    echo "" >> "$SHELL_CONFIG"
    echo "# ProdCheck CLI" >> "$SHELL_CONFIG"
    echo "export PATH=\"\$HOME/.local/bin:\$PATH\"" >> "$SHELL_CONFIG"
    
    print_status "Added $BIN_DIR to PATH in $SHELL_CONFIG"
    print_warning "Please run 'source $SHELL_CONFIG' or restart your terminal"
}

# Configure OpenAI API Key
configure_api_key() {
    print_info "Configuring OpenAI API Key..."
    
    echo ""
    echo "ProdCheck requires an OpenAI API key to function."
    echo "You can:"
    echo "  1. Enter your API key now (recommended)"
    echo "  2. Skip and configure it later manually"
    echo ""
    
    read -p "Would you like to enter your OpenAI API key now? (Y/n): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Nn]$ ]]; then
        print_info "Skipping API key configuration"
        echo "# To configure later, edit: $INSTALL_DIR/.env" > "$INSTALL_DIR/.env"
        echo "# OPENAI_API_KEY=your_api_key_here" >> "$INSTALL_DIR/.env"
        return
    fi
    
    echo ""
    echo "Please enter your OpenAI API key:"
    echo "(You can get one from: https://platform.openai.com/api-keys)"
    echo ""
    
    # Read API key securely (hidden input)
    read -s -p "OpenAI API Key: " API_KEY
    echo ""
    
    if [ -z "$API_KEY" ]; then
        print_warning "No API key entered. You'll need to configure it manually later."
        echo "# To configure, edit this file and add your API key" > "$INSTALL_DIR/.env"
        echo "# OPENAI_API_KEY=your_api_key_here" >> "$INSTALL_DIR/.env"
        return
    fi
    
    # Validate API key format (basic check)
    if [[ ! "$API_KEY" =~ ^sk-[a-zA-Z0-9] ]]; then
        print_warning "API key format seems incorrect (should start with 'sk-')"
        print_warning "Saving anyway - you can edit it later if needed"
    fi
    
    # Create .env file
    cat > "$INSTALL_DIR/.env" << EOF
# ProdCheck Configuration
# This file was created during installation

# OpenAI API Configuration
OPENAI_API_KEY=$API_KEY
OPENAI_MODEL=gpt-3.5-turbo
OPENAI_MAX_TOKENS=4000
OPENAI_TEMPERATURE=0.1

# Analysis Configuration  
MAX_FILE_SIZE_MB=1.0
INCLUDE_HIDDEN_FILES=false
LOG_LEVEL=INFO
LOG_FORMAT=json
DEFAULT_OUTPUT_FORMAT=html
EOF
    
    print_status "OpenAI API key configured successfully"
    echo ""
    print_info "Configuration saved to: $INSTALL_DIR/.env"
    print_warning "Keep your API key secure! This file contains sensitive information."
}

# Test installation
test_installation() {
    print_info "Testing installation..."
    
    # Add BIN_DIR to current PATH for testing
    export PATH="$BIN_DIR:$PATH"
    
    if command -v prodcheck >/dev/null 2>&1; then
        print_status "Installation test passed"
        
        # Test basic command (non-API)
        echo ""
        print_info "Running basic test..."
        if prodcheck list-checklists >/dev/null 2>&1; then
            print_status "Basic functionality test passed"
        else
            print_warning "Basic test failed, but CLI is installed"
        fi
        
        # Test API connection if key is configured
        if [ -f "$INSTALL_DIR/.env" ] && grep -q "^OPENAI_API_KEY=sk-" "$INSTALL_DIR/.env" 2>/dev/null; then
            print_info "Testing OpenAI connection..."
            if prodcheck test-connection >/dev/null 2>&1; then
                print_status "OpenAI connection test passed"
            else
                print_warning "OpenAI connection test failed - check your API key"
            fi
        fi
    else
        print_error "Installation test failed"
        exit 1
    fi
}

# Uninstall function
uninstall() {
    print_info "Uninstalling ProdCheck..."
    
    # Remove installation directory
    if [ -d "$INSTALL_DIR" ]; then
        rm -rf "$INSTALL_DIR"
        print_status "Removed installation directory"
    fi
    
    # Remove CLI wrapper
    if [ -f "$BIN_DIR/prodcheck" ]; then
        rm "$BIN_DIR/prodcheck"
        print_status "Removed CLI wrapper"
    fi
    
    print_status "ProdCheck uninstalled successfully"
    print_warning "You may want to remove the PATH entry from your shell config"
}

# Main installation function
main() {
    case "${1:-}" in
        "uninstall")
            uninstall
            exit 0
            ;;
        "test")
            test_installation
            exit 0
            ;;
        "--help"|"-h")
            echo "Usage: $0 [uninstall|test]"
            echo ""
            echo "Commands:"
            echo "  (no args)  Install ProdCheck CLI"
            echo "  uninstall  Remove ProdCheck installation"
            echo "  test       Test existing installation"
            echo "  --help     Show this help"
            exit 0
            ;;
    esac
    
    echo "Installing ProdCheck CLI to: $INSTALL_DIR"
    echo "CLI wrapper will be placed in: $BIN_DIR"
    echo ""
    
    read -p "Continue with installation? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "Installation cancelled"
        exit 0
    fi
    
    check_python
    setup_directories
    create_venv
    install_package
    configure_api_key
    create_wrapper
    update_path
    test_installation
    
    echo ""
    echo "=================================================="
    print_status "ProdCheck CLI installed successfully!"
    echo ""
    print_info "Usage:"
    echo "  prodcheck --help                              # Show help"
    echo "  prodcheck list-checklists                     # List available checklists"
    echo "  prodcheck assess <project> <checklist>        # Run assessment"
    echo "  prodcheck test-connection                      # Test OpenAI connection"
    echo ""
    print_info "Configuration:"
    echo "  Config file: $INSTALL_DIR/.env"
    echo "  Edit this file to update your OpenAI API key or other settings"
    echo ""
    print_warning "Note: You may need to restart your terminal or run:"
    print_warning "  source ~/.zshrc    (or ~/.bashrc)"
    echo ""
}

# Run main function with all arguments
main "$@"
