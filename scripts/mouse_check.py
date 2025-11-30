from pynput import mouse
import time

# Global variable to track the state of the left mouse button
left_mouse_held = False

def on_click(x, y, button, pressed):
    global left_mouse_held
    if button == mouse.Button.left:
        left_mouse_held = pressed

# Start the listener in a separate thread
listener = mouse.Listener(on_click=on_click)
listener.start()

print("Monitoring mouse left button... Press Ctrl+C to stop.")

try:
    while True:
        if left_mouse_held:
            print("Left mouse button is held down!")
        else:
            print("Left mouse button is not held down.")
        time.sleep(0.05) # Check every 50 milliseconds
except KeyboardInterrupt:
    print("\nMonitoring stopped.")
finally:
    listener.stop() # Stop the listener when done
    listener.join() # Wait for the listener thread to finish