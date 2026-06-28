# main.py - Python-Based Android App client using Kivy & WebSockets
import os
import io
import json
import base64
import queue
import threading
import time

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.camera import Camera
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics.texture import Texture
from kivy.utils import platform

# Native TTS wrapper (Plyer library handles native Android TTS)
try:
    from plyer import tts
    TTS_SUPPORTED = True
except Exception as e:
    print(f"Native Plyer TTS not available: {e}")
    TTS_SUPPORTED = False

class AIRAGMobileApp(App):
    def build(self):
        # State Variables
        self.is_streaming = False
        self.is_muted = False
        self.server_ip = "192.168.1.12:8000"
        self.last_spoken_text = ""
        self.last_spoken_time = 0
        
        # Load previously saved IP if available
        self.ip_file_path = os.path.join(self.user_data_dir, "server_ip.txt")
        if os.path.exists(self.ip_file_path):
            try:
                with open(self.ip_file_path, "r") as f:
                    saved_ip = f.read().strip()
                    if saved_ip:
                        self.server_ip = saved_ip
            except Exception as e:
                print("Failed to load saved IP:", e)
                
        # Request Android permissions at startup
        if platform == 'android':
            self.request_android_permissions()

        # Threading Queues
        self.send_queue = queue.Queue(maxsize=1)
        self.stop_signal = threading.Event()
        self.worker_thread = None

        # Build Clean Flat Light UI Layout
        # Root Layout: Vertically stacked
        root = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        # Style variables
        self.font_size_large = 20
        self.font_size_medium = 16
        self.font_size_small = 13
        
        # 1. Top Section: IP Setup and Server Connection Status
        setup_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=45, spacing=8)
        
        ip_label = Label(text="Server IP:", color=(0.1, 0.1, 0.1, 1), size_hint_x=None, width=70, font_size=self.font_size_medium, bold=True)
        self.ip_input = TextInput(text=self.server_ip, multiline=False, size_hint_x=0.6, font_size=self.font_size_medium, padding=[6, 6, 6, 6])
        
        self.status_label = Label(text="OFFLINE", color=(0.9, 0.1, 0.1, 1), font_size=self.font_size_medium, bold=True, size_hint_x=0.4)
        
        setup_box.add_widget(ip_label)
        setup_box.add_widget(self.ip_input)
        setup_box.add_widget(self.status_label)
        root.add_widget(setup_box)

        # 2. Viewfinder Section (Stacked using FloatLayout)
        self.viewport_layout = FloatLayout(size_hint_y=0.7)
        
        # Raw Camera preview (Bottom layer) - initialized dynamically
        self.camera_widget = None
        
        # Processed Overlay Image (Top layer)
        self.annotated_image = Image(size_hint=(1, 1), pos_hint={'x': 0, 'y': 0}, opacity=0.0)
        # Set placeholder SVG-like texture or black background initially
        
        self.viewport_layout.add_widget(self.annotated_image)
        root.add_widget(self.viewport_layout)

        # 3. Real-time guidance display text banner
        self.guidance_banner = Label(
            text="Camera stream paused. Press start.",
            color=(0.3, 0.3, 0.3, 1),
            font_size=self.font_size_medium,
            size_hint_y=None,
            height=40,
            bold=True
        )
        root.add_widget(self.guidance_banner)

        # 4. Bottom Controls Section
        controls_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=50, spacing=10)
        
        self.start_btn = Button(text="Start Stream", background_color=(0, 0.44, 0.95, 1), font_size=self.font_size_medium, bold=True)
        self.start_btn.bind(on_press=self.toggle_stream)
        
        self.mute_btn = Button(text="Mute", font_size=self.font_size_medium, bold=True)
        self.mute_btn.bind(on_press=self.toggle_mute)
        
        controls_box.add_widget(self.start_btn)
        controls_box.add_widget(self.mute_btn)
        root.add_widget(controls_box)

        # Clock interval to capture textures (runs at 8 FPS when active)
        Clock.schedule_interval(self.capture_frame_callback, 0.125)

        return root

    def request_android_permissions(self):
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.CAMERA])
        except Exception as e:
            print("Failed to request Android permissions:", e)

    def speak_tts(self, text, force=False):
        if self.is_muted or not text:
            return
            
        current_time = time.time()
        # Prevent repeating same guidance within 4 seconds unless critical
        if text == self.last_spoken_text and (current_time - self.last_spoken_time) < 4.0 and not force:
            return
            
        self.last_spoken_text = text
        self.last_spoken_time = current_time
        
        if TTS_SUPPORTED:
            try:
                tts.speak(text)
            except Exception as e:
                print("Plyer TTS Error:", e)
        else:
            print("[TTS Engine Output]:", text)

    def toggle_mute(self, instance):
        self.is_muted = not self.is_muted
        self.mute_btn.text = "Unmute" if self.is_muted else "Mute"
        if not self.is_muted:
            self.speak_tts("Voice feedback enabled.")

    def toggle_stream(self, instance):
        if self.is_streaming:
            self.stop_streaming()
        else:
            # Save IP configuration
            self.server_ip = self.ip_input.text.strip()
            try:
                with open(self.ip_file_path, "w") as f:
                    f.write(self.server_ip)
            except Exception as e:
                print("Failed to save IP:", e)
            self.start_streaming()

    def start_streaming(self):
        self.is_streaming = True
        self.start_btn.text = "Stop Stream"
        self.start_btn.background_color = (0.9, 0.2, 0.2, 1) # Solid Red
        
        # Initialize camera dynamically
        if not self.camera_widget:
            try:
                self.camera_widget = Camera(play=False, resolution=(640, 480), size_hint=(1, 1), pos_hint={'x': 0, 'y': 0})
                self.viewport_layout.clear_widgets()
                self.viewport_layout.add_widget(self.camera_widget)
                self.viewport_layout.add_widget(self.annotated_image)
            except Exception as e:
                print("Failed to initialize Camera widget:", e)
                self.guidance_banner.text = "Camera initialization failed."
                self.is_streaming = False
                self.start_btn.text = "Start Stream"
                self.start_btn.background_color = (0, 0.44, 0.95, 1)
                return
        
        # Turn on raw camera preview
        self.camera_widget.play = True
        self.annotated_image.opacity = 1.0 # Enable rendering of overlays
        
        # Reset worker Stop Signal
        self.stop_signal.clear()
        
        # Clear send queue
        while not self.send_queue.empty():
            try: self.send_queue.get_nowait()
            except queue.Empty: break

        # Start WebSocket thread
        self.status_label.text = "CONNECTING"
        self.status_label.color = (0.9, 0.5, 0.1, 1) # Orange
        self.worker_thread = threading.Thread(target=self.ws_worker_loop)
        self.worker_thread.daemon = True
        self.worker_thread.start()
        
        self.speak_tts("Starting camera stream.", force=True)

    def stop_streaming(self):
        self.is_streaming = False
        self.start_btn.text = "Start Stream"
        self.start_btn.background_color = (0, 0.44, 0.95, 1) # Solid Blue
        
        # Stop raw camera preview and release hardware
        if self.camera_widget:
            try:
                self.camera_widget.play = False
                self.viewport_layout.remove_widget(self.camera_widget)
            except Exception as e:
                print("Failed to stop Camera widget:", e)
            self.camera_widget = None
            
        self.annotated_image.opacity = 0.0 # Hide annotated display
        
        # Stop WebSocket worker
        self.stop_signal.set()
        
        self.status_label.text = "OFFLINE"
        self.status_label.color = (0.9, 0.1, 0.1, 1) # Red
        self.guidance_banner.text = "Camera stream paused. Press start."
        self.guidance_banner.color = (0.3, 0.3, 0.3, 1)
        
        self.speak_tts("Stream stopped.", force=True)

    def capture_frame_callback(self, dt):
        """Captures Kivy Camera texture, compresses to JPEG, and queues for sending."""
        if not self.is_streaming or not self.camera_widget:
            return
            
        texture = self.camera_widget.texture
        if not texture:
            return
            
        # Get raw RGBA pixels from Kivy texture
        try:
            size = texture.size
            pixels = texture.pixels
            
            # Pack details to compile inside thread to prevent dropping Kivy thread frames
            frame_payload = (pixels, size)
            
            # Put in queue, dropping older frames if queue is full
            try:
                self.send_queue.put_nowait(frame_payload)
            except queue.Full:
                # drop old frame, insert new
                try:
                    self.send_queue.get_nowait()
                    self.send_queue.put_nowait(frame_payload)
                except Exception:
                    pass
        except Exception as e:
            print("Failed to capture frame:", e)

    def ws_worker_loop(self):
        """Background WebSocket loop for sending base64 frames and receiving processed feeds."""
        import websocket # from websocket-client dependency
        
        ws_url = f"ws://{self.server_ip}/mobility/stream"
        print("Connecting to:", ws_url)
        
        ws = None
        try:
            ws = websocket.create_connection(ws_url, timeout=3.0)
            
            # Update Status to Connected
            Clock.schedule_once(lambda dt: self.set_status_connected(True), 0)
            
            # Keep receiving / sending
            ws.settimeout(0.01) # non-blocking socket checks
            
            while not self.stop_signal.is_set():
                # 1. Send queued frame if available
                try:
                    pixels, size = self.send_queue.get(timeout=0.01)
                    
                    # Convert raw RGBA texture pixels to JPEG in thread to avoid UI lag
                    from PIL import Image as PILImage
                    pil_img = PILImage.frombytes(mode='RGBA', size=size, data=pixels)
                    # Flip vertical (Kivy textures are bottom-up coordinate layout)
                    pil_img = pil_img.transpose(PILImage.FLIP_TOP_BOTTOM)
                    rgb_img = pil_img.convert('RGB')
                    
                    buffer = io.BytesIO()
                    rgb_img.save(buffer, format='JPEG', quality=50) # Compress to 50%
                    jpeg_bytes = buffer.getvalue()
                    
                    base64_frame = base64.b64encode(jpeg_bytes).decode('utf-8')
                    payload = json.dumps({"frame": base64_frame})
                    
                    ws.send(payload)
                except queue.Empty:
                    pass
                except Exception as e:
                    print("Error compressing/sending frame:", e)
                    break
                
                # 2. Check for responses
                try:
                    msg = ws.recv()
                    if msg:
                        data = json.loads(msg)
                        Clock.schedule_once(lambda dt, d=data: self.update_viewfinder_callback(d), 0)
                except websocket.WebSocketTimeoutException:
                    # Normal if no message received in 10ms
                    pass
                except Exception as e:
                    print("Error receiving WebSocket packet:", e)
                    break
                    
                time.sleep(0.01)
                
        except Exception as e:
            print("WebSocket thread failed to connect or crashed:", e)
            
        finally:
            if ws:
                try: ws.close()
                except Exception: pass
            Clock.schedule_once(lambda dt: self.set_status_connected(False), 0)

    def set_status_connected(self, connected):
        if not self.is_streaming:
            return
            
        if connected:
            self.status_label.text = "CONNECTED"
            self.status_label.color = (0.1, 0.8, 0.1, 1) # Green
            self.speak_tts("Connected to server.", force=True)
        else:
            self.status_label.text = "DISCONNECTED"
            self.status_label.color = (0.9, 0.1, 0.1, 1) # Red
            self.speak_tts("Disconnected from server.", force=True)
            self.stop_streaming()

    def update_viewfinder_callback(self, data):
        """Runs in the main Kivy UI thread to update Kivy texture overlays."""
        if not self.is_streaming:
            return
            
        guidance = data.get("navigation_guidance", "Path clear")
        risk = data.get("risk_level", "safe")
        annotated_frame_b64 = data.get("annotated_frame", "")

        # 1. Update text banner
        self.guidance_banner.text = guidance
        
        # Set flat background status colors based on risk
        if risk == "critical" or risk == "danger":
            self.guidance_banner.color = (0.9, 0.1, 0.1, 1) # Red
            self.speak_tts(f"Alert! {guidance}", force=True)
        elif risk == "warning":
            self.guidance_banner.color = (0.9, 0.5, 0.1, 1) # Orange
            self.speak_tts(guidance)
        else:
            self.guidance_banner.color = (0.1, 0.6, 0.1, 1) # Green
            self.speak_tts(guidance)

        # 2. Update Image Texture from base64
        if annotated_frame_b64:
            if "," in annotated_frame_b64:
                annotated_frame_b64 = annotated_frame_b64.split(",")[1]
            try:
                img_bytes = base64.b64decode(annotated_frame_b64)
                data_stream = io.BytesIO(img_bytes)
                core_img = CoreImage(data_stream, ext="jpg")
                self.annotated_image.texture = core_img.texture
            except Exception as e:
                print("Failed to render received overlay texture:", e)

    def on_stop(self):
        # Ensure streaming closes cleanly on app exit
        self.stop_signal.set()
        if self.camera_widget:
            try:
                self.camera_widget.play = False
            except Exception:
                pass
        super().on_stop()

if __name__ == '__main__':
    AIRAGMobileApp().run()
