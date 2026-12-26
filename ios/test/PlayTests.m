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

- (void)note:(NSString *)name text:(NSString *)text {
    [text writeToFile:[_out stringByAppendingPathComponent:[name stringByAppendingString:@".txt"]] atomically:YES encoding:NSUTF8StringEncoding error:nil];
}

/// 請外面的 run.sh 來看一下：它看到這個檔，就記下 App 與系統當時在做什麼。
- (void)look:(NSString *)why {
    [self note:@"look" text:[NSString stringWithFormat:@"%@，狀態 %ld\n%@", why, (long)_app.state, _app.debugDescription]];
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
        if (i == 15) {
            [self look:name];
        }
        [NSThread sleepForTimeInterval:1];
    }
    [self shot:[name stringByAppendingString:@"-failed"]];
    [self note:[NSString stringWithFormat:@"%@-failed", name] text:[NSString stringWithFormat:@"狀態 %ld\n%@", (long)_app.state, _app.debugDescription]];
    XCTFail(@"%@：中央是 %d,%d,%d，左上是 %d,%d,%d，預期 %d,%d,%d", name, got.r, got.g, got.b, corner.r, corner.g, corner.b, want.r, want.g, want.b);
}

- (BOOL)is:(Shade)a like:(Shade)b {
    return abs(a.r - b.r) < 40 && abs(a.g - b.g) < 40 && abs(a.b - b.b) < 40;
}

/// 點一下；right 是從右緣算，bottom 是從下緣算。
- (void)tapX:(double)x right:(BOOL)right bottom:(double)bottom {
    CGRect f = self.field;
    [self tap:CGPointMake(right ? CGRectGetMaxX(f) - x : CGRectGetMinX(f) + x, CGRectGetMaxY(f) - bottom)];
}

/// 把假原版放到 App 的 Documents 底下。
- (void)put:(NSString *)name {
    NSString *to = [[_data stringByAppendingPathComponent:@"Documents"] stringByAppendingPathComponent:name];
    NSError *error = nil;
    [NSFileManager.defaultManager createDirectoryAtPath:to.stringByDeletingLastPathComponent withIntermediateDirectories:YES attributes:nil error:&error];
    XCTAssert([NSFileManager.defaultManager copyItemAtPath:_zip toPath:to error:&error], @"%@", error);
}

/// 清掉 App 的檔案，像剛裝好一樣。
- (void)wipe {
    NSFileManager *files = NSFileManager.defaultManager;
    for (NSString *dir in @[@"Documents", @"Library/Application Support"]) {
        NSString *at = [_data stringByAppendingPathComponent:dir];
        for (NSString *name in [files contentsOfDirectoryAtPath:at error:nil]) {
            [files removeItemAtPath:[at stringByAppendingPathComponent:name] error:nil];
        }
    }
}

/// 在系統的選檔器裡找名稱以 name 開頭的項目，回報它中間的位置；沒有就是 CGPointZero。
/// 選檔器是系統另一個行程畫的，元素隨時會讀不到，所以只記位置，不留著元素之後再查。
/// 檔案與資料夾只認清單裡的那一項：標題列也寫著目前的資料夾，點了會跳出選單，把檔案蓋住。iPhone 底部的 Browse 才是按鈕。
- (CGPoint)item:(NSString *)name screen:(CGRect)screen {
    XCUIElementQuery *query = [name isEqualToString:@"Browse"] ? _app.buttons : _app.cells;
    XCUIElement *found = [query matchingPredicate:[NSPredicate predicateWithFormat:@"label BEGINSWITH %@", name]].firstMatch;
    id<XCUIElementSnapshot> now = found.exists ? [found snapshotWithError:nil] : nil; // 剛好不見了就是 nil，不算失敗
    if (now != nil && CGRectContainsRect(screen, now.frame)) {
        return CGPointMake(CGRectGetMidX(now.frame), CGRectGetMidY(now.frame));
    }
    return CGPointZero;
}

- (void)tap:(CGPoint)at {
    [[[_app coordinateWithNormalizedOffset:CGVectorMake(0, 0)] coordinateWithOffset:CGVectorMake(at.x, at.y)] tap];
}

/// 一路點到檔案，直到遊戲收下（說明不見了）。系統會記得上次的位置，所以從最後一項往前找，看得到哪一項就點哪一項。
/// 選檔器剛出現時點了可能沒反應，過一陣子再點一次，包括最後一項。
- (void)choose:(NSArray<NSString *> *)path {
    NSUInteger next = 0;
    NSDate *last = NSDate.date, *end = [NSDate dateWithTimeIntervalSinceNow:180];
    CGRect screen = _app.frame;
    XCUIElement *text = _app.staticTexts[@"說明"];
    while (text.exists && end.timeIntervalSinceNow > 0) {
        [NSThread sleepForTimeInterval:2]; // 等換頁的動畫
        NSUInteger from = next > 0 && last.timeIntervalSinceNow < -15 ? next - 1 : next;
        for (NSUInteger k = path.count; k-- > from;) {
            CGPoint at = [self item:path[k] screen:screen];
            if (!CGPointEqualToPoint(at, CGPointZero)) {
                [self shot:[NSString stringWithFormat:@"2-picker-%lu", (unsigned long)k]];
                [self tap:at];
                last = NSDate.date;
                next = k + 1;
                break;
            }
        }
    }
    if (text.exists) {
        [self shot:@"2-picker-failed"];
        NSError *error = nil;
        NSString *tree = [_app snapshotWithError:&error].dictionaryRepresentation.description;
        [self note:@"2-picker" text:[NSString stringWithFormat:@"%@\n畫面 %@，快照錯誤 %@\n%@", _app.debugDescription, NSStringFromCGRect(screen), error, tree]];
        XCTFail(@"%@：%@", next < path.count ? @"選檔器裡找不到" : @"點了，遊戲沒有收下", path[MIN(next, path.count - 1)]);
    }
}

/// 由玩家選檔。放在下一層，遊戲自己找不到。
- (void)pick {
    [_app.buttons[@"選擇 zip"] tap];
    [self choose:@[@"Browse", @"On My i", @"Uukrul", @"zz-pick", @"zz-game"]];
}

- (void)testPlay {
    NSFileManager *files = NSFileManager.defaultManager;
    [_app launch];
    XCUIElement *text = _app.staticTexts[@"說明"];
    XCTAssert([text waitForExistenceWithTimeout:90], @"沒有原版時看不到說明");
    XCTAssert([text.label containsString:@"原版"], @"說明是 %@", text.label);
    XCTAssert([text.label containsString:[@"我的 " stringByAppendingString:UIDevice.currentDevice.model]], @"說明是 %@", text.label);
    [self shot:@"1-no-original"];
    [self put:@"zz-pick/zz-game.zip"];
    [_app.buttons[@"再試一次"] tap];
    [NSThread sleepForTimeInterval:3];
    XCTAssert(text.exists, @"還沒選檔就開起來了");
    [self pick];
    [self expect:blue name:@"2-picked"];
    [_app terminate];

    [self wipe]; // 重來一次
    [_app launch];
    XCTAssert([text waitForExistenceWithTimeout:90], @"重開之後看不到說明");
    [self put:@"game.zip"];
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

/// 等到畫面上真的按得到。
- (BOOL)shown:(XCUIElement *)mark {
    for (int i = 0; i < 40; i++) {
        if (mark.exists && mark.hittable) {
            return YES;
        }
        [NSThread sleepForTimeInterval:0.5];
    }
    return NO;
}

/// 開啟一個 App，記下花多久、是不是真的看得到。看不到就留下畫面，再切過去一次。
- (BOOL)open:(XCUIApplication *)app mark:(XCUIElement *)mark note:(NSString *)note report:(NSMutableString *)report {
    [self note:@"relaunch" text:[report stringByAppendingFormat:@"%@：開啟中\n", note]]; // 卡在這裡時，看得出是哪一次
    NSDate *from = NSDate.date;
    [app launch];
    double launched = -from.timeIntervalSinceNow;
    BOOL shown = [self shown:mark];
    [report appendFormat:@"%@：啟動 %.1f 秒，看得到 %d（%.1f 秒），狀態 %ld", note, launched, shown, -from.timeIntervalSinceNow, (long)app.state];
    if (!shown) {
        [self shot:[NSString stringWithFormat:@"relaunch-%d-%@", note.intValue, app == _app ? @"game" : @"settings"]];
        [self look:note];
        [NSThread sleepForTimeInterval:60]; // 等 run.sh 記完
        [app activate];
        [report appendFormat:@"；再切過去一次，看得到 %d，狀態 %ld", [self shown:mark], (long)app.state];
    }
    [report appendString:@"\n"];
    [self note:@"relaunch" text:report];
    return shown;
}

/// 反覆收掉再開，每次都要真的看得到畫面。三種情形輪流：用過選檔器再開遊戲、用過選檔器再開系統的「設定」、
/// 沒用選檔器再開遊戲。這樣分得出是選檔器、遊戲，還是模擬器的事。
- (void)testRelaunch {
    int times = [NSProcessInfo.processInfo.environment[@"UUKRUL_RELAUNCH"] intValue], lost = 0;
    XCUIApplication *settings = [[XCUIApplication alloc] initWithBundleIdentifier:@"com.apple.Preferences"];
    XCUIElement *again = _app.buttons[@"再試一次"];
    NSMutableString *report = [NSMutableString string];
    [_app terminate];
    [self wipe];
    lost += ![self open:_app mark:again note:@"0-開頭" report:report];
    for (int i = 1; i <= times; i++) {
        int kind = i % 3;
        if (kind == 0) {
            [self put:@"game.zip"];
            [again tap];
        } else {
            [self put:@"zz-pick/zz-game.zip"];
            [self pick];
        }
        [self expect:blue name:@"relaunch-started"];
        [_app terminate];
        [self wipe];
        if (kind == 2) {
            [self open:settings mark:settings.cells.firstMatch note:[NSString stringWithFormat:@"%d-選檔後開設定", i] report:report];
            [settings terminate];
        }
        NSString *what = @[@"直接放檔後開遊戲", @"選檔後開遊戲", @"設定之後開遊戲"][kind];
        lost += ![self open:_app mark:again note:[NSString stringWithFormat:@"%d-%@", i, what] report:report];
    }
    XCTAssertEqual(lost, 0, @"%@", report);
}

@end
