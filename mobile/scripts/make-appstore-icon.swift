import AppKit
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

let assets = URL(fileURLWithPath: CommandLine.arguments[1])
let source = assets.appendingPathComponent("fomoofficer-icon.png")
let destination = assets.appendingPathComponent("appstore-icon.png")
let sourceData = try Data(contentsOf: source)

guard let sourceReader = CGImageSourceCreateWithData(sourceData as CFData, nil),
      let icon = CGImageSourceCreateImageAtIndex(sourceReader, 0, nil),
      let canvas = CGContext(
        data: nil,
        width: 1024,
        height: 1024,
        bitsPerComponent: 8,
        bytesPerRow: 0,
        space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue
      ) else {
  fatalError("Unable to load or render the Fomo Officer icon")
}

canvas.setFillColor(red: 17.0 / 255.0, green: 27.0 / 255.0, blue: 51.0 / 255.0, alpha: 1)
canvas.fill(CGRect(x: 0, y: 0, width: 1024, height: 1024))
canvas.draw(icon, in: CGRect(x: 0, y: 0, width: 1024, height: 1024))

guard let flattened = canvas.makeImage(),
      let writer = CGImageDestinationCreateWithURL(destination as CFURL, UTType.png.identifier as CFString, 1, nil) else {
  fatalError("Unable to encode the Fomo Officer App Store icon")
}
CGImageDestinationAddImage(writer, flattened, nil)
guard CGImageDestinationFinalize(writer) else {
  fatalError("Unable to write the Fomo Officer App Store icon")
}
