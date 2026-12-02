
from collections import deque
import tkinter as tk
from tkinter import messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import serial


# python app.py to run the program


class Application:
    def __init__(self, root):
        self.root = root
        root.title("PicBP")
        root.geometry("850x600")

        # Make sure the Arduino is connected
        try:
            self.arduino = serial.Serial(
                'COM3', 9600, timeout=0.1
            )
        except serial.SerialException:
            self.arduino = None
            # messagebox.showwarning(message="Arduino not connected.")

        # Data storage
        self.x_data = deque(maxlen=100)
        self.pressure = deque(maxlen=100)
        self.ppg = deque(maxlen=100)
        self.sample_number = 0

        # Change the voltage of motor
        self.voltage = tk.Entry(root)
        self.voltage.place(x=20, y=20, width=240, height=28)
        self.button1 = tk.Button(root, text="Update Speed", command=self.on_button1)
        self.button1.place(x=275, y=17, width=85, height=34)

        # Listbox
        self.listbox1 = tk.Listbox(root)
        self.listbox1.place(x=20, y=80, width=180, height=200)

        # Graph

        self.figure = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.figure.add_subplot(111)

        self.ax.set_title("Blood Pressure Monitor Data")
        self.ax.set_xlabel("Time (Samples)")
        self.ax.set_ylabel("Measured Values")
        self.ax.grid(True)

        # Data
        self.pressure_line, = self.ax.plot([], [], label="Pressure", color='blue')

        self.ppg_line, = self.ax.plot([], [], label="PPG", color='red')

        #Legend
        self.ax.legend(loc='lower right')

        self.canvas = FigureCanvasTkAgg(self.figure, master=self.root)
        self.canvas.get_tk_widget().place(x=220, y=80, width=600, height=400)
        self.canvas.draw()

        # Update
        self.update_graph()

    def on_button1(self):
        voltage_str = self.voltage.get().strip()

        # Check for valid numerical input
        try:
            voltage = float(voltage_str)
        except ValueError:
            messagebox.showwarning(message="Please enter a valid voltage value.")
            return

        if voltage < 0 or voltage > 8:
            messagebox.showwarning(message="Enter a voltage value between 0 V and 8 V.")
            return

        # Send voltage to Arduino
        if self.arduino and self.arduino.is_open:
            self.arduino.write(f"{voltage}\n".encode())

        self.listbox1.insert(tk.END, f"{voltage} V")

    def update_graph(self):

        # Receive data from Arduino
        if self.arduino and self.arduino.is_open:
            try:
                while self.arduino.in_waiting:
                    data = self.arduino.readline().decode('utf-8', errors='ignore').strip()

                    if data:
                        try:
                            # Expect pressure and PPG separated by comma
                            values = data.split(',')

                            pressure_value = float(values[0])
                            ppg_value = float(values[1])

                            self.sample_number += 1

                            self.x_data.append(self.sample_number)

                            self.pressure.append(pressure_value)

                            self.ppg.append(ppg_value)

                        except (ValueError, IndexError):
                            pass

            except serial.SerialException:
                pass

        # Update both graph lines
        self.pressure_line.set_data(self.x_data, self.pressure)

        self.ppg_line.set_data(self.x_data, self.ppg)

        # Adjust graph axes
        if self.x_data:

            self.ax.set_xlim(
                max(0, self.x_data[0] - 1),
                max(self.x_data[-1] + 1, 2)
            )

            all_values = (
                list(self.pressure) + list(self.ppg)
            )

            ymin = min(all_values)
            ymax = max(all_values)

            if ymin == ymax:
                ymin -= 1
                ymax += 1

            self.ax.set_ylim(
                ymin - 0.5, ymax + 0.5
            )

        # Redraw graph
        self.canvas.draw_idle()

        # Repeat every 100 milliseconds
        self.root.after(100, self.update_graph)


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
