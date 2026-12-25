// SPDX-License-Identifier: LicenseRef-RRSAL-1.0
// 在 iPhone 模擬器上用手指玩一遍（docs/spec/022 的驗收）。原版用 fake.py 寫的小程式代替：
// 開機是藍色，按 Enter 變粉紅，按 8 變灰，按 Esc 結束。
#import <UIKit/UIKit.h>
#import <XCTest/XCTest.h>

typedef struct { int r, g, b; } Shade;
static const Shade blue = {85, 85, 255}, pink = {255, 85, 255}, gray = {85, 85, 85}, white = {255, 255, 255};

@interface PlayTests : XCTestCase
@end

@implementation PlayTests {
    XCUIApplication *_app;
    NSString *_data, *_zip, *_out;
}

- (void)setUp {
    self.continueAfterFailure = NO;
    NSDictionary *env = NSProcessInfo.processInfo.environment;
    _data = env[@"UUKRUL_DATA"];
    _zip = env[@"UUKRUL_ZIP"];
    _out = env[@"UUKRUL_OUT"];
    XCTAssert(_data && _zip && _out, @"要由 ios/test/run.sh 執行");
    XCUIDevice.sharedDevice.orientation = UIDeviceOrientationLandscapeLeft;
    _app = [[XCUIApplication alloc] initWithBundleIdentifier:@"io.github.wicanr2.uukrulcht"];
}

/// 整個螢幕，轉成看到的方向。不用 _app.screenshot：橫向時它拿橫的尺寸去裁直的畫面，只剩一半。
- (UIImage *)shot:(NSString *)name {
    UIImage *raw = XCUIScreen.mainScreen.screenshot.image;
    CGSize from = raw.size;
    BOOL turn = from.width < from.height;
    UIGraphicsImageRendererFormat *format = [UIGraphicsImageRendererFormat new];
    format.scale = raw.scale;
    CGSize to = turn ? CGSizeMake(from.height, from.width) : from;
    UIImage *image = [[[UIGraphicsImageRenderer alloc] initWithSize:to format:format] imageWithActions:^(UIGraphicsImageRendererContext *c) {
        if (turn) { // 逆時針轉 90 度
            CGContextTranslateCTM(c.CGContext, 0, to.height);
            CGContextRotateCTM(c.CGContext, -M_PI_2);
        }
        [raw drawInRect:CGRectMake(0, 0, from.width, from.height)];
    }];
    if (name) {
        [UIImagePNGRepresentation(image) writeToFile:[_out stringByAppendingPathComponent:[name stringByAppendingString:@".png"]] atomically:YES];
    }
    return image;
}

/// 遊戲與按鈕的範圍，單位是 pt，相對於 App。
- (CGRect)field {
    return _app.otherElements[@"遊戲"].frame;
}

/// 原版 320×200 的一點在 App 裡的位置。算法和 play.Touch.Layout 相同。
- (CGPoint)at:(double)x y:(double)y {
    CGRect f = self.field;
    double k = MIN((f.size.width - 300) / 320, f.size.height / 200);
    return CGPointMake(CGRectGetMidX(f) + (x - 160) * k, CGRectGetMidY(f) + (y - 100) * k);
}

- (Shade)color:(CGPoint)p in:(UIImage *)image {
    CGSize size = _app.frame.size;
    int w = size.width, h = size.height;
    uint8_t *pixels = calloc(w * h, 4);
    CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef c = CGBitmapContextCreate(pixels, w, h, 8, w * 4, space, (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
    CGContextTranslateCTM(c, 0, h);
    CGContextScaleCTM(c, 1, -1);
    UIGraphicsPushContext(c);
    [image drawInRect:CGRectMake(0, 0, w, h)];
    UIGraphicsPopContext();
    uint8_t *q = pixels + ((int)p.y * w + (int)p.x) * 4;
    Shade out = {q[0], q[1], q[2]};
    CGContextRelease(c);
    CGColorSpaceRelease(space);
    free(pixels);
    return out;
}

/// 等畫面中央變成某個顏色，並確認左上角的白塊在該在的地方。
- (void)expect:(Shade)want name:(NSString *)name {
    Shade got = {0, 0, 0}, corner = got;
    for (int i = 0; i < 60; i++) {
        UIImage *image = [self shot:nil];
        got = [self color:[self at:160 y:100] in:image];
        corner = [self color:[self at:20 y:20] in:image];
        if ([self is:got like:want] && [self is:corner like:white]) {
            [self shot:name];
            return;
        }
        [NSThread sleepForTimeInterval:1];
    }
    [self shot:[name stringByAppendingString:@"-failed"]];
    XCTFail(@"%@：中央是 %d,%d,%d，左上是 %d,%d,%d，預期 %d,%d,%d", name, got.r, got.g, got.b, corner.r, corner.g, corner.b, want.r, want.g, want.b);
}

- (BOOL)is:(Shade)a like:(Shade)b {
    return abs(a.r - b.r) < 40 && abs(a.g - b.g) < 40 && abs(a.b - b.b) < 40;
}

/// 點一下；right 是從右緣算，bottom 是從下緣算。
- (void)tapX:(double)x right:(BOOL)right bottom:(double)bottom {
    CGRect f = self.field;
    CGVector to = CGVectorMake(right ? CGRectGetMaxX(f) - x : CGRectGetMinX(f) + x, CGRectGetMaxY(f) - bottom);
    [[[_app coordinateWithNormalizedOffset:CGVectorMake(0, 0)] coordinateWithOffset:to] tap];
}

- (void)testPlay {
    NSFileManager *files = NSFileManager.defaultManager;
    [_app launch];
    XCUIElement *text = _app.staticTexts[@"說明"];
    XCTAssert([text waitForExistenceWithTimeout:90], @"沒有原版時看不到說明");
    XCTAssert([text.label containsString:@"原版"], @"說明是 %@", text.label);
    [self shot:@"1-no-original"];
    [_app.buttons[@"選擇 zip"] tap];
    [NSThread sleepForTimeInterval:10];
    [self shot:@"2-picker"];
    [_app.debugDescription writeToFile:[_out stringByAppendingPathComponent:@"2-picker.txt"] atomically:YES encoding:NSUTF8StringEncoding error:nil];
    [_app terminate];

    [_app launch];
    XCTAssert([text waitForExistenceWithTimeout:90], @"重開之後看不到說明");
    NSError *error = nil;
    [files copyItemAtPath:_zip toPath:[_data stringByAppendingPathComponent:@"Documents/game.zip"] error:&error];
    XCTAssertNil(error);
    [_app.buttons[@"再試一次"] tap];
    [self expect:blue name:@"3-started"];
    XCTAssertFalse(text.exists, @"開起來之後說明還在");
    XCTAssert([files fileExistsAtPath:[_data stringByAppendingPathComponent:@"Documents/save/UUKRUL.EXE"]], @"存檔目錄不在 Documents");

    [self tapX:75 right:YES bottom:37]; // 確定
    [self expect:pink name:@"4-enter"];
    [self tapX:75 right:NO bottom:137]; // 方向盤的上
    [self expect:gray name:@"5-up"];
    [self tapX:75 right:YES bottom:269]; // 設定
    [NSThread sleepForTimeInterval:2];
    [self shot:@"6-settings"];
    [self tapX:75 right:YES bottom:269];
    [self expect:gray name:@"7-closed"];

    [XCUIDevice.sharedDevice pressButton:XCUIDeviceButtonHome]; // 回主畫面再回來
    [NSThread sleepForTimeInterval:3];
    [_app activate];
    [self expect:gray name:@"8-back"];
    [XCUIDevice.sharedDevice pressButton:XCUIDeviceButtonHome]; // 收掉程式，重開要回到同一個畫面
    [NSThread sleepForTimeInterval:3];
    [_app terminate];
    [_app launch];
    [self expect:gray name:@"9-resumed"];
    [self tapX:75 right:YES bottom:37];
    [self expect:pink name:@"10-enter"];
    [self tapX:75 right:YES bottom:95]; // 選單，也就是 Esc：遊戲結束，回到開頭
    [self expect:blue name:@"11-restarted"];
}

@end
