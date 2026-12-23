// sim-keyboard.swift <udid> <on|off>: connects or disconnects the simulator's hardware keyboard, like Simulator.app ›
// I/O › Keyboard › Connect Hardware Keyboard, for a script or an Xcode without Simulator.app.
// With a keyboard attached, iPadOS draws a focus ring around the selected row: it ends up in the captures.
// Run on a booted simulator: swift sim-keyboard.swift <udid> off
// Uses CoreSimulator, a private framework of Xcode's tools: a Mac-side helper only, never code for an app. It may break
// with a new Xcode; the menu of Simulator.app is the fallback.
import Foundation
let args = CommandLine.arguments
guard args.count == 3 else { print("usage: sim-keyboard.swift <udid> <on|off>"); exit(2) }
guard dlopen("/Library/Developer/PrivateFrameworks/CoreSimulator.framework/CoreSimulator", RTLD_NOW) != nil else { print("no CoreSimulator"); exit(1) }
let ctxClass: AnyClass = NSClassFromString("SimServiceContext")!
let devDir = (ProcessInfo.processInfo.environment["DEVELOPER_DIR"] ?? "/Applications/Xcode.app/Contents/Developer") as NSString
typealias CtxFn = @convention(c) (AnyClass, Selector, NSString, UnsafeMutablePointer<NSError?>?) -> AnyObject?
let ctxSel = NSSelectorFromString("sharedServiceContextForDeveloperDir:error:")
let ctxImp = method_getImplementation(class_getClassMethod(ctxClass, ctxSel)!)
var err: NSError?
guard let ctx = unsafeBitCast(ctxImp, to: CtxFn.self)(ctxClass, ctxSel, devDir, &err) else { print("ctx", err as Any); exit(1) }
typealias SetFn = @convention(c) (AnyObject, Selector, UnsafeMutablePointer<NSError?>?) -> AnyObject?
let setSel = NSSelectorFromString("defaultDeviceSetWithError:")
let setImp = method_getImplementation(class_getInstanceMethod(object_getClass(ctx), setSel)!)
guard let set = unsafeBitCast(setImp, to: SetFn.self)(ctx, setSel, &err) else { print("set", err as Any); exit(1) }
let devices = (set as AnyObject).value(forKey: "devices") as! [AnyObject]
guard let dev = devices.first(where: { (($0.value(forKey: "UDID") as? NSUUID)?.uuidString ?? "") == args[1] }) else { print("no device"); exit(1) }
typealias KbFn = @convention(c) (AnyObject, Selector, Bool, UInt32, UnsafeMutablePointer<NSError?>?) -> Bool
let kbSel = NSSelectorFromString("setHardwareKeyboardEnabled:keyboardType:error:")
let kbImp = method_getImplementation(class_getInstanceMethod(object_getClass(dev), kbSel)!)
let ok = unsafeBitCast(kbImp, to: KbFn.self)(dev, kbSel, args[2] == "on", 0, &err)
print(ok ? "ok    hardware keyboard \(args[2])" : "ko    \(err.map { "\($0)" } ?? "refused")")
exit(ok ? 0 : 1)
